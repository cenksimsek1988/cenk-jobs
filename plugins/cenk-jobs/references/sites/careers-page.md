# careers-page.com: site notes for filling a form

Read by the applier, and by a session that fills this site's form, with `../filling.md`.

- Draft: no draft known.
- The form is in a shadow root (`application-root`): a selector from `document` finds none of its fields; query
  from that root.
- Upload: `file_upload` cannot reach the form's file input. Make a temporary file input in the page itself, send
  the CV to it with `file_upload`, assign its `files` to the form's input and dispatch `change`; then remove the
  temporary input and check the file's name on the form.
- The form's fields, before it is opened: `api.careers-page.com/open/v1/job-posts/<id>/application-form` (public
  JSON). Example: `.../job-posts/123/application-form` lists every question of that posting's form.
