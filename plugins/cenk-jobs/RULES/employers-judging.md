# cenk-jobs rules: judging an employer

A part of `RULES.md`. Read for a hand check, a level to judge, a finding to record, a decision (one verdict's
listed companies too) or a withdrawal. The
run's steps (the lookup order, a possible match, reviews, the shared list, running applications):
`RULES/employers.md`.

## Categories and levels

An employer is checked in eight shared categories: ties to the state of Israel,
defence industry, animal cruelty, climate and environmental harm, sexism, human rights, working conditions, and
sanctions (the UN Security Council list plus the lists the person follows, in `lists`). The person's own filters are
extra categories (`"custom": true`). A category counts only with a crime-level problem: credible news from
established outlets, a court ruling, a fine, a sanctions listing or an official list, each with its source link.
- **Levels, as found:** a finding is direct, indirect or undecided ("An undecided level", below) by the plugin's
  levels for its category (`employer.py rules`
  shows them), never by the person's own rules. General: direct = the employer, its group or its majority owner;
  indirect = a minority investor, an investor's other holdings, a partner, a customer, or another firm between them.
  Defence: direct = a defence offering (a defence product line, or a defence sales team or page); indirect = no
  defence line, but named sales to the defence industry, armed forces or a defence ministry; a general product open
  to anyone is no tie (`clear`, with that fact). Police belong to a state category.
  A new fact that removes a finding's basis re-judges its level. Example: "indirect, not used by armed forces", then
  the employer's own page names armed forces as users: direct.
- **An undecided level:** when a detailed search leaves a finding open between direct and indirect, record it as
  `level=undecided` with what is missing in its fact, never as direct. It excludes nothing and holds nothing up: the
  Questions page asks the person "Allow, or exclude?", and the search and the applications go on meanwhile.
  `employer.py record ... flagged` without `level=` is refused; a stored finding with no level is a lead: it reads as
  "unknown" and never counts. Example: `employer.py record "Acme" defence flagged
  level=undecided fact="a reseller lists an army as a customer; Acme's own pages name none" source=<url>`.

## The person's rules

- **The person's own rules** for a category are its `notes` in `EMPLOYER_RULES`. Example: "a defence product offered
  in a state, with no customer named, counts as sold to its armed forces". A finding in a category with notes gets a
  second check against them: `own_level` direct, indirect or none (not counted), with the rule it meets, beside the
  finding, which stays as found. A note that limits which employers are acceptable (an action rule, example:
  "Western countries only") never lowers the level: the level stays as found and the category's action decides,
  exclude or ask; only a note about what counts as a tie sets another level or none. The workflow runs it
  (`excl-own:`); by hand: `employer.py own "<name>" <category>
  <direct|indirect|none> why="<the rule>"`. No finding, no second check. Each second check keeps the fingerprint of
  the notes it judged against (`own_rules`); other notes make it due again, and the earlier one counts until then.
  `employer.py check "<name>"` lists the due ones in `recheck` and says "discuss" instead of "allow" while one is due.
- **What happens** is the person's choice per category, in `EMPLOYER_RULES`: direct `exclude` / `discuss` (default) /
  `allow`; indirect `exclude` / `discuss` (default) / `warn` / `allow`; or a whole category allowed. They change any of them by
  saying so ("exclude defence companies", "indirect ties are fine there, just warn me"): write it there at
  once, with `{date, field, new}` in `changes` (field example: `defence.notes`).
- **One list** of the person's employers: `EMPLOYER_CHECKS`, each employer with its findings and the person's
  decisions (`employer.py decide "<name>" <exclude|allow> [<category>] [--group]`; `--group` also covers the group's
  units: "Acme" covers "Acme Cloud Services"). No separate name lists. Every exclusion shows the finding behind it,
  or, for a held exclusion (0.85.0: a screen's on the master record, no check behind it), where it was held: `held:
  exclude from the screen of 2026-12-05`. A unit's own entry stands over its group's (its decision and checks; the
  group's checks fill only categories it has none in); `decide "Acme Cloud" allow` on a unit the group excludes
  settles that unit alone. The held exclusion of every group that covers a unit counts beside the unit's own (a
  unit's own entry, made later, does not lift it); a unit's own held is lifted only by decisions on the unit itself.
  Example: Acme Cloud holds its own held; `decide Acme allow --group` leaves it excluded; `decide "Acme Cloud" allow`
  lifts it.
- **A held exclusion** (`held` in the entry): an exclusion no check carries, a screen's on the master record or the
  part of the tracker's exclude the records do not carry (`employer.py one-verdict`). It stands until the person
  allows the employer as a whole, or every category it names (none named: only the whole allow), and never goes into
  a report that leaves the folder. Example: `check Acme`: `"reasons": ["held: exclude from the screen of
  2026-12-05"]`; `decide Acme allow defence` keeps it, `decide Acme allow` lifts it. A held of verdict `discuss`
  (the middle state): an exclusion that rested on findings of its categories; once they no longer exclude the
  employer and the person decided nothing since, it is `discuss`, not allow, until they allow it (as a whole or each
  category it names) or exclude it. Example: Acme out on a defence finding, the finding cleared: `check Acme`
  discuss. `decide Acme exclude climate`, then `decide Acme allow climate`: they cancel out.
- **Never checked:** an entry with no finding, decision or held exclusion (a limit, employee reviews or unknown checks
  alone): the free lookup and the cheap check run for it (0.85.0). Example: `limit Initech 3`: `"never_checked": true`.

## State categories and sanctions

- **State categories**, for the employer and its parent or majority owner. `israel` is the only default one; another
  state is added only when the person names it (a category with `"state"` and its `lists`), never inferred.
  1. Lists: the category's `lists`. For Israel: the BDS movement's current targets (bdsmovement.net, "What to
     boycott"; past successes do not count), the UN OHCHR settlement-business database (latest edition), Who Profits
     (read its index `/companies?page=N`; its search does not filter), AFSC Investigate. A hit is a direct tie.
  2. From the company's own site, careers page or annual report, each answer with a source link. Direct:
     founded in the state or headquartered there (example: a software firm founded in Tel Aviv and now based in San
     Francisco); an owner from the state; operating only there or working only for it; selling to a
     body of the state or a state-owned company (government, ministries, armed forces, police, state companies).
     Indirect: its own office, R&D team or subsidiary there (example: "Tel Aviv" on its careers page); selling there,
     itself or through a reseller; a minority investor, an investor's other holdings, or another firm between it and
     the state. No tie: self-service users from the state (a portal anyone signs up to).
  For a small or new brand, find the parent or majority owner first (company registry, the site's legal notice).
  When the person discusses whether a state tie is acceptable, offer state lists as options: their own country's,
  the EU's, the UN's, or another they name. Their choice goes into that category's `lists`.
  Nothing found after both steps is recorded as `unknown` with the fact "nothing found: <what was checked>", never
  `clear`.
- **Sanctions:** a name check of the employer, its group and its owner on the lists the person follows (`lists`). No
  state-level rule: which lists count is the person's setting, never the plugin's.

## Recording a finding

- **Records, top-down:** `names.json` (every lookup key of every saved name and alias, one entry each) refers to the
  summary `EMPLOYER_CHECKS` (verdict, decisions, a held exclusion, a status per category, links), which refers to
  files per employer and scope in `EMPLOYERS_DIR/<name>/`: `checks.json`, `environment.json`, `history.json`. A
  question about ties opens only `checks.json`. Only `employerlib.py` knows this; `employer.py split --apply` moves an
  older file into it.
- A category not checked stays "unknown"; never write "clear" without having looked.
- Record every finding as found, direct, indirect or undecided, whatever the person decides: a decision never turns a
  finding into "clear", and never changes its category or level. The shared list holds findings only (category,
  level, fact, source); decisions, settings and `own_level` stay in the person's own files. The shared blacklist
  keeps every sourced finding, so each person's own rules decide. Findings reach it
  through the weekly usage report, with the person's yes. `employer.py outgoing [--since <date>]` writes them alone as
  a file the developer merges (`employer.py merge <file>`): every flagged, sourced finding with a settled level, quick
  ones included, masked as the usage report is (one whose source link holds private text, or of
  an employer named after the person, stays home). Example: `outgoing --since 2026-11-01` -> `12 employers, 15
  findings (defence 6, israel 9), 6 from a quick check`.
- A finding of the quick check alone (`excl-quick:`, at most 2 searches) is saved with `"quick": true` (`track.py
  sync`; by hand `employer.py record ... --quick`) and shown as "from a quick check" on the shared list. In the
  records a full screen's check of that category replaces it (the same finding keeps its second check); on the shared
  list any full check replaces it, and a quick one never replaces a full one, whichever report comes first.

## Withdrawal

- **Withdrawal:** an excluded employer the person applied to, once it writes beyond an automatic confirmation (an
  invitation to a step, a task or test, a recruiter's mail) or offers a job; also an employer that a new check or a
  rule change excludes while its process runs. Ask the person first, in two questions: send a withdrawal mail at
  all? Give the reason? No mail: nothing is drafted. A mail: draft it from `templates/withdrawal-email.txt`, the
  version with the reason (the employer's sourced fact) or the one without it (facts only), as a Gmail draft; the
  person sends it. Example: invited to online tasks, then a direct tie is found: ask, then a draft.
- A draft always has a recipient. A no-reply sender: the recruiter named in the mail, else the careers contact on the
  employer's own site (example: `careers@` on its FAQ page), else the privacy contact on the posting; check each on
  its page, never guess an address. An employer kept only for practice, or one that already rejected the person,
  gets none.

## One verdict (0.85.0)

- After `employer.py one-verdict --apply` (`references/migrate.md`) a company's verdict is the records' alone, which
  `track.py` and the folders read too. One it listed keeps its word until the person's `employer.py decide` settles
  it: a whole decision always; a category one an allow, clear or discuss, or an exclude whose own cause it lifts,
  never a `verifying`. A listed `override` is never settled (a whole exclude typed on it excludes at once by the
  records; its keys wait): the override out of TRACKER_SETTINGS, one `track.py sync`, then decide.
