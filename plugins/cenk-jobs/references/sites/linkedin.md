# LinkedIn Easy Apply: site notes for filling a form

Read by the applier, and by a session that fills this site's form, with `../filling.md`.

- Draft: no draft known; a held Easy Apply dialog is lost when its tab closes.
- An Easy Apply form's fields show only once it is open: the funnel prepares no letter for it, and the session writes
  one only when the open form shows a cover-letter field (`../filling.md`, `LETTERS`).
- LinkedIn Easy Apply fills screening answers saved from earlier applications (example: 3 years of a skill, where the
  record says 6): check every prefilled number against the record before Review. Its salary fields take a number
  only: `50000`, not "EUR 50,000 a year" ("Invalid input").
- "Upload resume" creates its file input only when clicked, and opens the system's file picker: block the picker
  by script first (example: a capture-phase `click` listener on `input[type=file]` that calls `preventDefault()`),
  click "Upload resume", then send the chosen CV version to the new input with `file_upload`.
- Picking a resume draws the list again with new ids: read which file is checked by its name, never by an id read
  before. Example: the checked row reads `Jane-Doe-CV-backend.pdf`.
- The Easy Apply dialog is in a shadow root: a selector from `document` finds none of its fields; read it with
  `find` or `read_page`, or query from the dialog's shadow root.
- "Follow company" is ticked by default on the review page: untick it before Submit (an optional consent stays
  off, `../filling.md`).
- Easy Apply's work-experience page blocks Next on an entry without dates. Never invent dates or delete an entry:
  the job waits (`needs-person`) and the person fixes the entry on LinkedIn.
