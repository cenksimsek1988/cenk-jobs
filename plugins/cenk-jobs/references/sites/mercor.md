# Mercor: site notes

Read by the search session for Mercor's openings, by a session that meets a Mercor page from another board, and by
a session that applies on Mercor. A talent platform: `marketplaces.md` holds what all of them share.

- Draft: the person's Mercor profile holds the answers; an application reuses it.
- A source of its own: the openings list `https://work.mercor.com/explore`, read in the person's signed-in Chrome
  (the person has a profile there). Saved as an agent row with no alert, its terms made from the master record:
  `searches.py add "Mercor" --generated alert=no` (none from the record: it writes nothing and says so), read like
  a site without alerts (newest first, stop at the last check); each posting found is added with
  `found_by=agent:mercor` and the term it searched, `found_term=<term>`. A sign-in page there is the person's step:
  a sign-in task item with the tab open (RULES/run.md, "Problems and what a run holds back").
- A Himalayas link that lands on Mercor (its onboarding or its explore list) is a Mercor posting, read as Mercor:
  never recorded as a blocked form. Find the role on the explore list and record its Mercor link as the job's
  `apply_url`. Example: a Himalayas "Apply now" redirecting to `work.mercor.com/...` onboarding.
- A slow page: wait about 60 s and reload once before calling it blocked (RULES.md, "Claude in Chrome").
