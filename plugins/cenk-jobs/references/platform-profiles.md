# Platform profiles

Read when a job site asks for its own profile before or beside an application (Indeed, MyGreenhouse,
freelancermap and the like). `../RULES.md` wins over this file.

- A platform profile is not an application form: it stays on the site for every later application. It is filled
  from the master record and the profile, as a form is (`filling.md`), with the CV the plan chose.
- Its pay fields: `profilelib.py get cenk-jobs pay_on_profiles` (0.98.0). `true`: the pay rule's figure in the
  field's currency and unit, rounded as a form's (`filling-session.md`, the pay figures). `false` or unset: the field
  stays empty, and a figure already there is left as it is. Never on a CV, letter, hand-off or shared document.
  Example: Indeed's "desired pay" with `true`: the pay rule's yearly figure in EUR, typed 60000.
- MyGreenhouse (my.greenhouse.io): a CV upload re-parses the CV and overwrites the education and employment
  sections. After every upload there, read both sections again and correct them from the master record before
  leaving the page. Example: an unfinished degree the parse wrote as awarded is set back to its own words.
- A photo or file field that opens the browser's own file picker (`window.showOpenFilePicker`, which the browser
  tools cannot drive): `chrome.md`, "Uploads". Example: Indeed's profile photo.
