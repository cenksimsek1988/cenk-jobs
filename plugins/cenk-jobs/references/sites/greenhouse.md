# Greenhouse: site notes for filling a form

Read by the applier, and by a session that fills this site's form, with `../filling.md`.

- Draft: none; a Greenhouse form has no account to keep one.
- MyGreenhouse (my.greenhouse.io), the candidate's own profile: a CV upload overwrites education and employment;
  read both again and correct them from the master record after every upload (`../platform-profiles.md`).
- (session) The form's questions, before opening Chrome: `https://boards-api.greenhouse.io/v1/boards/<board>/jobs/<id>?questions=true`.
- (session) The search saves that form beside the posting's text, as `<job id>.questions.json` in `POSTINGS_DIR`,
  for the fit check. Example: `{"open": "yes", "letter_field": "yes", "questions": [...]}`.
- Open the plain embed form, `job-boards.greenhouse.io/embed/job_app?for=<board>&token=<job id>`, not
  the employer's heavy careers page. When the embed answers "error processing your application", use the form on
  the employer's own careers page.
- Greenhouse, signed in, after the location pick: the form can render again, clear typed fields or add education
  rows from the stored profile. Fill the location early, read the whole form again before Submit and remove the
  rows that are wrong.
- Greenhouse, signed in: the candidate profile prefills a stored resume of unknown date and the name in capitals.
  Replace both on every Greenhouse form: upload the CV the plan chose, type the name as the records write it.
- Type every text field with the keyboard (`computer` `type`): a value set by script can drop from React's state and
  vanish at Submit. Autofill fires on the first keystroke: it doubles the name, attaches a stored CV and adds
  education rows. Select the field's text before typing, remove the added rows, and upload the plan's CV again.
- A react-select (a dropdown with a text input): focus its input by script, type the filter with the keyboard tool
  (or press ArrowDown), read which option is focused, then click that option in `.select__menu`. Never typed text
  plus Enter: a filter "5" can leave "0" focused. A value set by script does not open the list. Seen 24 Nov.
- Some forms show two "Submit application" buttons: the form's own is the last one.
