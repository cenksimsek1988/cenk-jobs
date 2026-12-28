# careers-page.com

- The form is inside a shadow root (`application-root`): a selector from `document` finds none of its fields; `find` does, or a query from that root.
- `file_upload` does not reach the form's own file input. Add a file input of your own to the page, send the CV to it, assign its `files` to the form's input, dispatch `change`, and remove yours. Then check the file's name on the form.
