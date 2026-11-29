# Zoho Recruit: site notes for filling a form

Read by the applier, and by a session that fills this site's form, with `../filling.md`.

- Draft: no draft known.
- Submit can fail silently: the form stays and shows no message. The application is sent only once the page shows
  "Success! Thank you"; until then it is not submitted. Seen 23 Nov.
- The salutation list can be French (`M.`, `Mme`, `Mlle`): pick the one that matches the profile's salutation, or
  leave it blank under `OPTIONAL_FIELDS=off`.
- City is a typeahead: type the city, pick it from the list, and it fills State and Country; check both after.
- A Zoho Recruit posting page is drawn by script: `fetch_jd.py` prints "<job id> chrome | <link> | ..."; read it in
  the person's Chrome and save its text with `fetch_jd.py <job id> --posting --text <file>`.
