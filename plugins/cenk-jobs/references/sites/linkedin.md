# LinkedIn Easy Apply

- The dialog is in a shadow root: read it with `find` or `read_page`.
- It fills in answers saved from earlier applications: compare each number with the brief.
- A pay field takes digits only: `50000`.
- "Upload resume" makes its file input on the click and opens the system's file window. Stop that first by script (a capturing click listener on `input[type=file]` that prevents the default), click, then send the CV with `file_upload`. The list is drawn again: check the chosen file by its name.
- "Follow company" comes ticked on the last page: untick it.
- A work-experience entry without dates blocks Next: the person corrects it on LinkedIn. Never invent a date or delete an entry.
- A dialog that was closed is lost; there is no draft.
