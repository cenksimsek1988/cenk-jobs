# Employers: who is left out, and why

The person decides which employers they do not work for. Their rules are in `career-records/employer-rules.json`, a rule for each category: ties to a state, defence, animal cruelty, climate, sexism, human rights, working conditions, sanctions, and their own. `employer.py rules` prints them as they apply.

## What a verdict does

`employer.py check "<name>"` reads what is known, costs nothing, and answers:
- `exclude`: no application, ever. The scripts refuse it as well.
- `discuss`: applications go on. The person is asked once, after the employer answered with a step; the script puts that question.
- `allow`: go on. A finding their rules only warn of is told to them when the first step comes, and stops nothing.
- Names under `possible`: it may be a saved employer under another name, and counts as `discuss` until you settle it. Look at both (the site's legal notice), then `employer.py alias "<saved name>" "<other name>"`, with `--not` when they are two.

`never_checked` is no verdict: say "not checked yet", never "clear".

## How employers get checked

- In a screening, by itself: each fit's employer that nobody checked gets a quick look on the web, and a finding that would exclude it is checked by a second agent.
- Before the first hiring step, in full: `screen.py start <new folder> --check "<name>"`, then as in `../skills/search/SKILL.md`, "Screen". It counts for 90 days. `track.py step ... add` leaves a to-do for it.
- By hand, when the person asks about one: `employer.py check`, then `employer_lookup.py "<name>" --site <its own site> --record` (public data, no model), then the full check above if they want to know more.

## A finding by hand

`employer.py record "<name>" <category> flagged level=direct fact="<one sentence>" source=<link>`

- Only a serious problem that a credible source states: a court, a regulator, an official list, an established newspaper. With its link; without one it is only a lead.
- The level is what was found, never what the person thinks of it. `direct`: the employer, its group or its majority owner. `indirect`: a minority investor, a partner, a customer, another firm between. Each category can say it more exactly (`employer.py rules`). `undecided`: a careful search left it open; the person is asked, and nothing waits for it.
- Looked and found nothing: `clear`, with what you looked at. Could not find out: `unknown`. Never `clear` without a look.
- A decision of the person never changes a finding, and a finding never a decision.
- A state is a category only when the person named it. Never infer one.

`employer.py own` holds a finding against the person's own notes on that category, when they have some. Notes whose words exclude such an employer win over what its level would do: `excluded=yes`.

## The person's word

- On one employer: `employer.py decide "<name>" exclude|allow [<category>]`; `--group` when it holds for the whole group. It prints the applications that run there.
- On a category ("defence companies never", "warn me about indirect ties"): change `action`, `indirect` or `notes` of that category in `employer-rules.json`, and add `{"date", "field", "new"}` to its `changes`. This is the one record file you edit yourself. Then `employer.py rules` shows whether it was understood, and `employer.py running` names the applications that it touches.
- The employer's own limit on applications: `employer.py limit "<name>" 3 180`, at most 3 in 180 days.

## When an employer they applied to is excluded

Ask, do not act: withdraw or go on? One question an employer: `questions.py add general "Withdraw from Acme? <the finding>" job=<id> options="yes:Withdraw|no:Go on"`.

They withdraw:
1. Ask whether a mail goes out, and whether it gives the reason. No mail is a good answer too, above all when the employer never wrote more than a receipt.
2. The mail: `../templates/withdrawal-email.txt`, facts only, to the person who wrote. A no-reply sender: the recruiter named in the mail, else the careers address on the employer's own site. Never a guessed address. It goes out as `../skills/mail/SKILL.md` says, always on the person's word.
3. `track.py outcome <id> declined <day> why=ethics category=<category>`.

## Reviews by employees

Worth a look when the person prepares a step or asks: one web search for the name with "employee reviews". Keep the rating and up to six topics, never a review's text or a name: `employer.py reviews "<name>" reviews=120 rating=3.8 complaints="long hours; high turnover" source=<link>`. None found: `reviews=0`. They change no verdict.
