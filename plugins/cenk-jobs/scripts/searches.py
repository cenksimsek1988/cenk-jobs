"""The person's saved searches (SEARCHES in job-search.env, default apply/searches.json): one row per search.

A row with an email alert is read from Gmail at every run; a site without alerts is searched on every weekday
by default (every=<days> for a longer gap), never on a Saturday or Sunday: a check that falls there is due on
Monday. A LinkedIn row (source=linkedin) is due on any day, weekends too (0.95.0). So a run looks only at what
is new instead of searching every site again. A search never read is due at once.

python -I searches.py add "<site>" "<query>" alert=yes gmail="<Gmail query>"     a search with an email alert
python -I searches.py add "<site>" "<query>" alert=no                            a site without alerts, every weekday
python -I searches.py add "<site>" "<query>" alert=no every=7                    the same, every 7 days
python -I searches.py add "<site>" "<terms>" source=<kind> board=<name> [place="<terms>"] [mode=remote|any]
                                                                                 a search collect_postings.py reads
                                                                                 without a model (method script);
                                                                                 kinds: greenhouse, lever, ashby,
                                                                                 smartrecruiters, workable, linkedin,
                                                                                 and the remote feeds remotive,
                                                                                 remoteok, jobicy (tag=<tags>: by
                                                                                 tag), himalayas, arbeitnow,
                                                                                 workable-search (no board),
                                                                                 weworkremotely (board=<category>, or
                                                                                 none: the whole feed),
                                                                                 remoterocketship and
                                                                                 himalayas-search (board=<country>,
                                                                                 tech=<stack> for the first). Boards
                                                                                 and workable-search: every 7 days by
                                                                                 default. mode: remote
                                                                                 (LinkedIn's remote filter, and the
                                                                                 text must say remote) or any.
                                                                                 region=eu: an EU greenhouse or lever
                                                                                 board (job-boards.eu.greenhouse.io,
                                                                                 jobs.eu.lever.co), read from its EU
                                                                                 API
python -I searches.py add "<site>" --generated [key=value ...]                   a row whose terms the master record
                                                                                 gives (0.89.0, terms --generate's, each
                                                                                 on by auto), none asked; no term from
                                                                                 the record: one line, exit 1, nothing
                                                                                 written. Example: add "Mercor"
                                                                                 --generated alert=no (an agent row)
python -I searches.py import <profile.json>                                      rows from a profile: {"linkedin":
                                                                                 [{location, remote, queries}],
                                                                                 "boards": [{source, board, site} or a
                                                                                 file of them], "feeds": [names]}; a
                                                                                 row already saved is kept; a new row
                                                                                 with no query while ROLE_TERMS is
                                                                                 unset: one line, nothing written
python -I searches.py rates                                                      per row: found, screened by the
                                                                                 funnel, real fits (high or normal)
                                                                                 and the rate; then the rows with 20+
                                                                                 screened and no real fit, to ask the
                                                                                 person about
python -I searches.py rates --terms [<id>]                                       per row and term (0.89.0), the jobs
                                                                                 found in the last 30 days: found, high,
                                                                                 normal, long-shot, weak, and the skips
                                                                                 by reason code and gap kind; a job with
                                                                                 no found.term counts for its row, as
                                                                                 "(no term)"
python -I searches.py terms <id>                                                 a row's terms (0.89.0), one line each:
                                                                                 its state (on, retired, removed), by
                                                                                 whom (auto, person), since and why. The
                                                                                 row's query stays its on terms, in
                                                                                 order; a row with no terms reads as
                                                                                 before: its query's terms on, by the
                                                                                 person
python -I searches.py terms <id> add "<term>" [by=auto reason="<why>"]           a term on: the person's (his add brings
                                                                                 back a term he removed); by=auto: the
                                                                                 plugin's, refused for a term he removed
                                                                                 or one it retired in the last 90 days.
                                                                                 A row with no terms of its own takes
                                                                                 ROLE_TERMS as its own first (less the
                                                                                 terms he removed), so it keeps them
python -I searches.py terms <id> remove "<term>"                                 the person's removal: never generated or
                                                                                 added by the plugin again; refused for
                                                                                 the row's last term on (searches.py
                                                                                 every <id> off turns the row off)
python -I searches.py terms <id> retire "<term>" reason="<why>"                  the plugin's: off, not generated again
                                                                                 for 90 days; refused for a term he
                                                                                 removed
python -I searches.py terms <id>|--all --generate [--apply]                      each row's terms from the master record
                                                                                 (the CV versions' titles split at the
                                                                                 middle dot, the profile's past roles,
                                                                                 skills by level and recency, the word
                                                                                 forms engineer/developer, lead/team
                                                                                 lead), shaped for the row's source and
                                                                                 added to its terms within its budget: a
                                                                                 page a term (Remote Rocketship,
                                                                                 Remotive, Workable search 8 terms,
                                                                                 Himalayas search 4), LinkedIn's OR
                                                                                 query (200 characters), a board's or
                                                                                 feed's title words (8), an agent row's
                                                                                 role terms (5); never a term on, one
                                                                                 the person removed or one retired in
                                                                                 the last 90 days. A row that never had
                                                                                 terms starts from ROLE_TERMS, less the
                                                                                 terms the person removed on its
                                                                                 source's rows. First line: "from the
                                                                                 record: <n> role terms (...)", or
                                                                                 "from the record: none". --all: every
                                                                                 row not off, gone or an email alert;
                                                                                 each of those one line ("search 6
                                                                                 Acme: left out (off)"). Prints; --apply
                                                                                 writes, each added term on by auto
python -I searches.py refine [--apply]                                           after the fit results are recorded
                                                                                 (0.89.0; the search skill and the run
                                                                                 call it after track.py sync): a term
                                                                                 with a high or normal fit in 30 days
                                                                                 stays; one with 10 or more graded and
                                                                                 none high or normal is retired by auto
                                                                                 and the row's next generated term takes
                                                                                 its place: 'terms: search 12 "go
                                                                                 developer" retired (11 graded, no good
                                                                                 fit; mostly seniority) -> "go engineer"
                                                                                 added' (a row's last term with no other
                                                                                 to try is kept, said so). A title word
                                                                                 clearly worse than the rest (0.105.0:
                                                                                 its judged jobs' good fits, one-sided
                                                                                 Fisher exact, Benjamini-Hochberg at 5%;
                                                                                 evaluate.py words) with no good fit, no
                                                                                 word of a row's terms, ROLE_TERMS or
                                                                                 the record's roles and skills, no stop
                                                                                 word, no word of a place, none the need
                                                                                 or no rule matches, is proposed, at
                                                                                 most 3 a run, never written: 'title
                                                                                 rule proposed: "sales" (40 judged, none
                                                                                 good, p 0.00022, domain): yes:
                                                                                 searches.py rules learn "sales"; no:
                                                                                 searches.py rules remove "sales"'. A
                                                                                 learned rule no longer clearly worse is
                                                                                 proposed for removal once (--apply
                                                                                 marks it asked). Each line goes into
                                                                                 the run's report as printed; none:
                                                                                 "refine: no change". Without --apply
                                                                                 nothing is written
python -I searches.py list                                                       one line per search (a LinkedIn row's
                                                                                 place id: "| geo <id>"; a held title:
                                                                                 | held: "<title>" since <date>)
python -I searches.py set <id> geo=<digits>|geo=                                 a LinkedIn row's place id, as its
                                                                                 search address takes it (geoId=,
                                                                                 0.88.0); digits only, else one line,
                                                                                 exit 1; geo= clears it (needs geo at
                                                                                 the next plan, 0.99.0)
python -I searches.py mail-done <YYYY-MM-DD> [<message id> ...]                  a completed mail check (0.99.0): the
                                                                                 day it started (the next query
                                                                                 starts the day before it), and the
                                                                                 mails it left
                                                                                 pending (the set replaced); an
                                                                                 earlier day or a bad id: one line,
                                                                                 nothing written. Its time is kept
                                                                                 too, for the dashboard, and "pages
                                                                                 behind" printed (0.101.0)
python -I searches.py due [--json] [--all]                                       the searches due today; with none
                                                                                 saved, one line that says so; --json:
                                                                                 the due rows as one JSON list. A
                                                                                 script row outside the scope (below)
                                                                                 is left out: "outside the scope: ..."
                                                                                 A "held:" or "outside the scope:"
                                                                                 line is whole at the day's first due
                                                                                 and when new or changed; later the
                                                                                 same day one counts line: "held 1,
                                                                                 outside the scope 2: searches.py due
                                                                                 --all" (kept in searches-due.json
                                                                                 beside the tracker); --all: every
                                                                                 line, nothing kept. A held title of a
                                                                                 due row: its "held:" line too.
                                                                                 --json --since <YYYY-MM-DD[THH:MM]>:
                                                                                 a script row read since then is due
                                                                                 too (collect_postings.py and
                                                                                 linkedin.py pass a window given by
                                                                                 hand)
python -I searches.py scope-ok <id>                                              keep a row outside the scope: the
                                                                                 person said so
python -I searches.py query <id> "<terms>" [by=auto reason="<why>"]               a row's terms, replaced; example: a
                                                                                 Remote Rocketship title with no page
                                                                                 left out. 0.89.0: each term it leaves
                                                                                 out is removed by the person (never
                                                                                 generated or added by the plugin
                                                                                 again), each new one on, by him;
                                                                                 by=auto (suggest's commands): left out
                                                                                 is retired, new is on by auto, and a
                                                                                 term he removed is refused
python -I searches.py sites [--add]                                              the sites of the tracker's jobs that
                                                                                 have no saved search, most jobs first;
                                                                                 --add: a script row for each employer
                                                                                 whose job links are on a board the
                                                                                 script reads, named by the employer,
                                                                                 its terms ROLE_TERMS, or with none set
                                                                                 the master record's (0.89.0, terms
                                                                                 --generate's, on by auto)
python -I searches.py fail <id> <code>                                          a script search's board answered with
                                                                                 an error; two 404s in a row make it
                                                                                 "gone": no longer due, listed with it
python -I searches.py every <id|source> <days|off>                               how often a row (or every row of a
                                                                                 source) is read; example: every
                                                                                 greenhouse 7; off: never due again
                                                                                 (a number turns it back on)
python -I searches.py hold <source> "<cause>"                                    a source that cannot be read
                                                                                 (example: linkedin "429 on every
                                                                                 page"): its rows leave "due" until
                                                                                 release; the person is asked at once
python -I searches.py release <source>                                           the person fixed it or said skip
python -I searches.py release <id> "<title>"                                     a Remote Rocketship title held for no
                                                                                 page (no-page): fetched again, its
                                                                                 count from 0
python -I searches.py no-page <id> <run start> ["<title>" ...]                   a Remote Rocketship row's titles with
                                                                                 no page in the run that started then
                                                                                 (collect_postings.py, 0.88.0): each
                                                                                 counted once a run, kept on the row as
                                                                                 no_page {title: {runs, run, held}};
                                                                                 two runs in a row hold it: "held:
                                                                                 search 146 "principal engineer": no
                                                                                 page in 2 runs in a row" (not fetched,
                                                                                 asked once); a title not held and not
                                                                                 named (its page came back) is dropped
python -I searches.py discover --file <links file>                               board discovery: one link per line
                                                                                 (web search results); prints each
                                                                                 board a script reads that has no
                                                                                 row yet: "new <kind> <board> <link>",
                                                                                 and " region=eu" after an EU board's
                                                                                 link; a board name with a space is
                                                                                 quoted ("Acme Labs"); a saved EU
                                                                                 board without region=eu gets it
python -I searches.py suggest [--days <n>] [--from <dir>]                        Remote Rocketship, checked one page
                                                                                 each: the rows' titles with no title
                                                                                 page (the generic list comes back),
                                                                                 the titles of the last n days' fits
                                                                                 (default 30) and the countries of the
                                                                                 scope's remote regions the rows lack;
                                                                                 prints the query and add commands,
                                                                                 changes nothing (the person's yes
                                                                                 first; its query commands say by=auto:
                                                                                 a title it drops is retired, never
                                                                                 removed by him); --from: saved pages
                                                                                 (rocketship-<country>-<title>.html)
python -I searches.py rules [--write]                                            the title rules in use (SEARCH_RULES,
                                                                                 default apply/search-rules.json),
                                                                                 checked: their keys, or why they
                                                                                 cannot be read; --write: the default
                                                                                 (templates/search-rules-example.json)
                                                                                 when there is no file yet. Then each
                                                                                 learned rule: 'learned: "sales"
                                                                                 (domain, 40 judged, 0 good, p 0.00022,
                                                                                 2026-12-17)' (before 0.105.0: '6 skips
                                                                                 in 30 days'), or removed by the person;
                                                                                 one that names a place says so; each
                                                                                 declined word: 'declined: "sales"
                                                                                 (2026-12-17): never proposed'. Then
                                                                                 each saved search's term a rule drops
                                                                                 (0.103.0): 'against your searches: the
                                                                                 title rule "no" (solution architect)
                                                                                 leaves out every title of the term
                                                                                 "solution architect" (search 12): ...'
python -I searches.py rules learn "<word>"                                       the person's yes to a title rule refine
                                                                                 proposes now (0.105.0): into "no", kept
                                                                                 in "learned" with its numbers; a word
                                                                                 not proposed now is refused (exit 1)
python -I searches.py rules remove "<word>"                                      a learned title rule out of "no", kept
                                                                                 as removed: never learned again; a word
                                                                                 never learned is declined: never
                                                                                 proposed (0.105.0)
python -I searches.py done <id> found=<n>                                        record that a search was read, and
                                                                                 how many postings it found (found= is
                                                                                 needed: 0 when none)
python -I searches.py owe <id> <YYYY-MM-DDTHH:MM>                                a row left due before it was ever
                                                                                 read whole keeps the window's start
                                                                                 it still owes (since; the earliest
                                                                                 kept); done clears it
python -I searches.py seen <url> [<url> ...]                                     says "new" or "known" per link (at
                                                                                 least one)
python -I searches.py seen --file <links file>                                   the same, one link per line in a file
python -I searches.py mail-query                                                 the run's one Gmail query (0.98.0):
                                                                                 -from:me, the three labels left out,
                                                                                 after: the later of GMAIL_SINCE and
                                                                                 the day before the last mail-done
                                                                                 day (0.99.0; the day before:
                                                                                 0.101.0, Gmail's date is Pacific
                                                                                 time);
                                                                                 then "pending: <id> ...", the mails
                                                                                 an earlier check left, read by id.
                                                                                 The query takes any
                                                                                 of the keywords, the alert subjects
                                                                                 (MAIL_SUBJECTS), each alert row's
                                                                                 from: sender and each LOGINS site's
                                                                                 mail domain, each once. Example:
                                                                                 -from:me -label:"cenk-jobs/Done" ...
                                                                                 (interview OR ... OR
                                                                                 subject:"job alert" OR
                                                                                 from:jobalerts-noreply@linkedin.com
                                                                                 OR from:greenhouse.io)
Outside the scope: a script row of office or hybrid postings (mode not remote) whose every place is in NOT_PLACES, or,
once the person has set the scope's any_mode_places (career_view.py scope), names none of them and is named by none,
as whole words. Example: a LinkedIn row "Berlin" with any_mode_places Springfield. Seen 20 Nov: city rows the person
had dropped gave 89 of 103 postings out of scope. Words only: a city inside an accepted country is named outside
when neither names the other ("Milan" with any_mode_places Italy); the person keeps it with scope-ok.
Add --env <job-search.env> anywhere to pick the env file; --today <YYYY-MM-DD> reads "due" as of that day. The file is
SEARCHES, else searches.json beside TRACKER; every write goes through recordlib.py (STALE, exit 3: run it again).
add also takes note="<text>". Example: searches.py add "Acme careers" "engineering" alert=no note="no alert offered, 2026-11-13"
Example: searches.py add LinkedIn "Backend engineer, remote" alert=yes gmail="from:jobalerts-noreply@linkedin.com newer_than:2d"
"""
import argparse
import copy
import datetime
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import recordlib  # noqa: E402
import searchterms as stt  # noqa: E402
from trackerlib import PAGES_BEHIND, held_titles, link_key, scope_of, terms, title_has  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

args = sys.argv[1:]
env_arg = None
if "--env" in args:
    i = args.index("--env")
    if i + 1 >= len(args):
        sys.exit(cli.usage(__doc__, __file__))
    env_arg = args[i + 1]
    del args[i:i + 2]
as_of = None
if "--today" in args:
    i = args.index("--today")
    as_of = args[i + 1] if i + 1 < len(args) else ""
    del args[i:i + 2]
    try:
        datetime.date.fromisoformat(as_of)
    except ValueError:
        sys.exit("--today takes a date, YYYY-MM-DD")
ASK_AFTER = 20  # screened postings with no real fit before the person is asked about the search
if not args or args[0] not in ("add", "list", "due", "done", "seen", "sites", "fail", "import", "rates", "every",
                               "discover", "scope-ok", "query", "suggest", "rules", "hold", "release", "owe", "set",
                               "no-page", "terms", "refine", "mail-query", "mail-done"):
    sys.exit(cli.usage(__doc__, __file__))
for stream in (sys.stdout, sys.stderr):  # a row's site or place in any letter, on any code page
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")


class Usage(argparse.ArgumentParser):
    """A 0.89.0 command's arguments: a wrong call ends in the command's usage lines, exit 2."""

    def error(self, message):
        print(cli.usage(__doc__, __file__), file=sys.stderr)
        sys.exit(2)


def parsed(argv, *spec, flags=()):
    """argv read by argparse: spec the positionals as (name, nargs), flags the store_true options."""
    p = Usage(prog="searches.py", add_help=False, allow_abbrev=False)
    for name, nargs in spec:
        p.add_argument(name, nargs=nargs)
    for flag in flags:
        p.add_argument(flag, action="store_true")
    return p.parse_args(argv)


def wrong():
    Usage().error("")


env = jsenv.load(env_arg, __file__)
today = datetime.date.fromisoformat(as_of) if as_of else datetime.date.today()
if args[0] == "rules" and args[1:2] == ["remove"]:
    # rules remove "<word>" (0.89.0): a learned title rule out of "no", kept as removed: never learned again.
    word = parsed(args[2:], ("word", None)).word
    try:
        raw, rules_at, rules_base = stt.read_rules(env)
    except stt.Fault as problem:
        sys.exit(str(problem))
    if raw is None:
        sys.exit(f"no title rules at {recordlib.shown(env, rules_at)}: no learned rule to remove")
    if not stt.unlearn(raw, stt.key(word), today.isoformat(), "person"):
        gone = next((e for e in stt.learned(raw) if jsenv.plain(e["word"]) == jsenv.plain(stt.key(word))), None)
        if gone is not None:  # removed or declined before: refused, nothing written
            sys.exit(f'"{stt.key(word)}" was removed or declined on {gone.get("removed")}: nothing written '
                     f'(searches.py rules lists it)')
        stt.decline(raw, stt.key(word), today.isoformat())  # 0.105.0: the person's no to a proposal
        stt.save_rules(env, rules_at, raw, rules_base)
        print(f'declined: the title word "{stt.key(word)}": never proposed')
        sys.exit(0)
    stt.save_rules(env, rules_at, raw, rules_base)
    print(f'removed: the learned title rule "{stt.key(word)}": out of "no", never learned again')
    sys.exit(0)
if args[0] == "rules" and args[1:2] != ["learn"]:
    # The person's title rules (0.48.0), checked as collect_postings.py reads them; --write puts the default in place
    # once (seen 23 Nov: no rules file existed, so no title rule ran and every row's terms filtered its titles).
    import collect_postings as cp
    rules_path = stt.rules_path(env)
    seen = recordlib.shown(env, rules_path)
    if "--write" in args[1:]:
        template = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "templates",
                                                 "search-rules-example.json"))
        if os.path.isfile(rules_path):
            print(f"{seen} exists: left as it is")
        elif not os.path.isfile(template):
            sys.exit(f"the default title rules are missing from the plugin ({template}): reinstall it")
        else:
            with open(template, encoding="utf-8-sig") as fh:
                recordlib.write_file(rules_path, fh.read())
            print(f"wrote {seen}: the default title rules (templates/search-rules-example.json)")
    if not os.path.isfile(rules_path):
        sys.exit(f"no title rules at {seen}: every row's terms filter its titles (searches.py rules --write)")
    have = cp.title_rules(env)  # exits naming the problem when a value is no regular expression
    keep = (env.get("ROW_TERMS") or "").strip().lower() == "filter"
    print(f"{seen}: {', '.join(k for k in cp.RULE_KEYS if k in have) or 'no rule'}; "
          + ("ROW_TERMS=filter: every row's terms filter its titles" if keep
             else "need is set: a searching row's terms only search" if "need" in have
             else "no need: every row's terms filter its titles"))
    try:
        raw = stt.read_rules(env)[0]
    except stt.Fault as problem:
        sys.exit(str(problem))
    named = stt.place_words(cp.NAMED_PLACES)
    for e in stt.learned(raw):  # 0.89.0: the rules learned, those the person removed, and (0.105.0) declined
        if e.get("removed") and not e.get("date"):
            print(f'declined: "{e["word"]}" ({e["removed"]}): never proposed')
            continue
        numbers = (f'{e.get("count", "?")} judged, {e["good"]} good, p {e.get("p", "?")}' if "good" in e else
                   f'{e.get("count", "?")} skips in {stt.WINDOW} days')
        print(f'learned: "{e["word"]}" ({e.get("reason", "?")}, {numbers}, '
              f'{e.get("date", "?")})' + (f": removed by the person {e['removed']}" if e.get("removed") else
                                          f': names a place, which is never learned now: searches.py rules remove '
                                          f'"{e["word"]}" takes it out' if jsenv.plain(e["word"]) in named else ""))
    # 0.103.0: a saved search's term whose own words a title rule drops: each of its titles is left out.
    try:
        saved = [r for r in cp.saved_rows(env) if isinstance(r, dict) and not r.get("off") and not r.get("gone")]
    except SystemExit as problem:
        saved = []
        print(f"your searches: not read ({problem}): their terms are not compared with the title rules")
    against = {}
    for r in saved:
        for term in terms(r.get("query")) or terms(env.get("ROLE_TERMS")):
            clash = cp.rule_against(term, [term], {k: have[k] for k in ("no", "soft_no", "need") if k in have})
            if clash and clash[1] in ("no", "soft_no"):
                against.setdefault((term, clash[1], clash[2]), []).append(r.get("id"))
    for (term, key, what), ids in sorted(against.items()):
        print(f'against your searches: the title rule "{key}" ({what}) leaves out every title of the term "{term}" '
              f"(search {', '.join(map(str, ids))}): change the rule, or searches.py terms <id> remove \"{term}\"")
    sys.exit(0)
PATH = env.path("SEARCHES") if env.get("SEARCHES") else os.path.join(jobstore.records_dir(env), "searches.json")
PATH = os.path.normpath(PATH)


BASE = ""


def load():
    """The saved searches; a file that is no JSON, or holds no "searches" list, ends in one line (the rule of
    collect_postings.saved_searches)."""
    global BASE
    try:
        data, BASE = recordlib.load(env, "searches", {
            "_about": "Saved searches: read from alert emails, or checked on a schedule (searches.py).", "searches": []})
    except ValueError as problem:
        sys.exit(f"{recordlib.shown(env, PATH)}: not readable JSON ({fault(problem)})")
    if not isinstance(data, dict) or not isinstance(data.get("searches"), list):
        sys.exit(f'{recordlib.shown(env, PATH)}: not saved searches (a JSON object with a "searches" list)')
    return data


TERMS_AT = {}  # row id -> the terms a LinkedIn row searched when this command read it


def look_back(data):
    """A LinkedIn row read before that got a new term: its next window starts LOOK_BACK days back (its since, as a row
    never read whole), or the term's older postings would stay behind its last read (0.103.0). It costs no more pages:
    a row is one page, newest first. Every other source's answer is looked at again whole (collect_postings.py)."""
    back = (today - datetime.timedelta(days=stt.LOOK_BACK)).isoformat() + "T00:00"
    for r in data["searches"]:
        if r.get("last_checked") and r.get("id") in TERMS_AT and set(stt.live(r)) - TERMS_AT[r["id"]] \
                and not str(r.get("since") or "9") < back:
            r["since"] = back


def save(data):
    global BASE
    look_back(data)
    BASE = recordlib.save(env, "searches", data, BASE, "searches.py", indent=1)


def fault(problem):
    """A file's fault in a line: its type, and a JSONDecodeError's line and column."""
    if isinstance(problem, json.JSONDecodeError):
        return f"{type(problem).__name__} at line {problem.lineno} column {problem.colno}"
    return type(problem).__name__


def pairs(items):
    return dict(item.split("=", 1) for item in items if "=" in item)


# Remote feeds: no board needed (weworkremotely: board=<category> picks one, none reads the whole feed).
FEEDS = ("remotive", "remoteok", "jobicy", "himalayas", "arbeitnow", "workable-search", "weworkremotely")
COUNTRY_FEEDS = ("remoterocketship", "himalayas-search")  # board=<country>
SOURCES = ("greenhouse", "lever", "ashby", "smartrecruiters", "workable", "linkedin") + FEEDS + COUNTRY_FEEDS
# Read weekly by default (19 Nov: 0 new fits from 1,091 board postings; Workable search 0 fits): a new row's every.
WEEKLY = ("greenhouse", "lever", "ashby", "smartrecruiters", "workable", "workable-search")
MODES = ("remote", "any")
key_of = link_key  # 0.101.0: one job, one key, trackerlib's rule (track.py and tune.py the same)


BOARDS = (("greenhouse", r"(?:job-)?boards(?:\.eu)?\.greenhouse\.io/(?:embed/job_app\?for=)?([\w-]+)"),
          ("lever", r"jobs(?:\.eu)?\.lever\.co/([\w-]+)"),
          ("ashby", r"jobs\.ashbyhq\.com/((?:[\w.-]|%[0-9A-Fa-f]{2})+)"),  # an encoded character too ("Acme%20Labs")
          ("smartrecruiters", r"jobs\.smartrecruiters\.com/([\w-]+)"), ("workable", r"apply\.workable\.com/([\w-]+)"))


REGIONS = ("eu",)  # a board's own region: its API host (collect_postings.API_EU)


def board_of(url):
    """(source, board, region) for a job link on a board the script reads, else None. The region is "eu" for an EU
    host (jobs.eu.lever.co, job-boards.eu.greenhouse.io), else "". The board as the address has it, decoded once.
    Example: "https://jobs.ashbyhq.com/Acme%20Labs/<id>" -> ("ashby", "Acme Labs", "")."""
    for source, pattern in BOARDS:
        m = re.search(pattern, url or "", re.I)
        if m and m.group(1).lower() not in ("api", "embed", "j", "jobs"):
            return source, urllib.parse.unquote(m.group(1)), "eu" if ".eu." in m.group(0).lower() else ""
    return None


def is_due(row):
    if row.get("gone") or row.get("off"):
        return False  # its board is not found (the coordinator fixes or removes the row), or it was turned off
    last = row.get("last_checked")
    if not last:
        return True
    if row.get("alert"):
        return (today - datetime.date.fromisoformat(last[:10])).days >= 1
    if today.weekday() >= 5 and row.get("source") != "linkedin":
        return False  # a site search waits for Monday; an alert's emails and LinkedIn are read on any day (0.95.0)
    return (today - datetime.date.fromisoformat(last[:10])).days >= int(row.get("every_days") or 1)


def outside_scope(row, not_places, scope_places):
    """A script row of office or hybrid postings whose every place is outside the scope (the docstring says when). A
    row the person kept (scope_ok) never is."""
    if row.get("method") != "script" or row.get("mode") == "remote" or row.get("scope_ok"):
        return False
    own = terms(row.get("place"))

    def out(place):
        if title_has(place, not_places):
            return True
        return scope_places is not None and not (title_has(place, scope_places)
                                                 or any(title_has(s, [place]) for s in scope_places))
    return bool(own) and all(out(p) for p in own)


def scope_check():
    """outside_scope with the person's NOT_PLACES and the scope's any_mode_places (None when not set)."""
    not_places, scope_places = terms(env.get("NOT_PLACES")), scope_of(env)[1]
    return lambda row: outside_scope(row, not_places, scope_places)


def host_of(url):
    return urllib.parse.urlparse(url.strip()).netloc.lower().removeprefix("www.")


def covers(row, host):
    """A saved search covers a host when its site's name is in it ("LinkedIn" in linkedin.com) or it names the host."""
    host = jsenv.plain(host)
    name = re.sub(r"[^a-z0-9]", "", jsenv.plain(row.get("site", "")))
    words = jsenv.plain(" ".join(row.get(k, "") for k in ("site", "query", "gmail", "note")))
    return (len(name) >= 3 and name in re.sub(r"[^a-z0-9]", "", host)) or host in words


data = load()
TERMS_AT.update({r["id"]: set(stt.live(r)) for r in data["searches"] if isinstance(r, dict) and r.get("id")
                 and r.get("source") == "linkedin"})
changed = []  # rows regioned() changed


def regioned(hit):
    """A saved row of an EU board without its region (saved before 0.81.0: read from the US host, often marked gone)
    gets region=eu, is due again, and is named in one line."""
    if hit[2] != "eu":
        return
    for r in rows:
        if (r.get("source"), (r.get("board") or "").lower()) == (hit[0], hit[1].lower()) and r.get("region") != "eu":
            r["region"] = "eu"
            r.pop("gone", None)
            r.pop("fails", None)
            changed.append(r["id"])
            print(f"search {r['id']} {r.get('site', '')}: region=eu set (an EU board, read from its EU API); due again")
rows = data["searches"]
# A blocked source, held until the person fixes it or says skip (0.50.3; seen 27 Nov: LinkedIn answered 429 on every
# row, and each run tried it again). Example: {"linkedin": {"cause": "429 on every page", "since": "2026-11-27"}}.
holds = data.get("holds") if isinstance(data.get("holds"), dict) else {}


def record_terms():
    """searchterms.record_terms, a master record that cannot be read ending in its one line."""
    try:
        return stt.record_terms(env)
    except stt.Fault as problem:
        sys.exit(str(problem))


def title_guards(jobs, made):
    """The words no title rule is proposed from (searchterms.propose): every row's terms (before this run's changes),
    ROLE_TERMS, the record's roles and skills (a skill's name is never a word to drop); and every place's words
    (0.103.0): the known countries and regions, the person's and the searches' places, and every place the saved jobs'
    own labels name, in whatever language. Example: (["go developer", "kafka"], {"italy", "milano", ...})."""
    import collect_postings as cp
    scope = scope_of(env)
    keep = [t for r in rows for t in stt.live(r)] + terms(env.get("ROLE_TERMS")) + [t for t, _ in made["roles"]] \
        + made["skills"]
    named = stt.place_words(cp.NAMED_PLACES, [env.get("PLACES"), env.get("NOT_PLACES"), env.get("REMOTE_REGIONS")],
                            scope[0] or [], scope[1] or [], [r.get("place") for r in rows],
                            [j.get("location") for j in jobs])
    return keep, named


def made_terms(said):
    """searchterms.record_terms; a master record that cannot be read gives none, with its line in said."""
    try:
        return stt.record_terms(env)
    except stt.Fault as problem:
        said.append(f"refine: no generated term: {problem}")
        return {"roles": [], "skills": [], "counts": {}}


def from_line(made):
    counts = ", ".join(f"{k} {n}" for k, n in made["counts"].items())
    if not made["roles"] and not made["skills"]:
        return f"from the record: none ({counts})"
    return f"from the record: {len(made['roles'])} role terms, {len(made['skills'])} skills ({counts})"


def generate_into(row, made):
    """The generated terms added to the row (searchterms.generated, after seeded: ROLE_TERMS first for a row with no
    terms of its own), each on by auto; one line each, or one saying nothing was added."""
    removed = stt.removed_terms(rows, row.get("source"))
    stt.seeded(row, terms(env.get("ROLE_TERMS")), today.isoformat(), removed)
    head = f"search {row['id']} {row['site']} ({stt.shape_of(row)[2]})"
    adds = stt.generated(row, made, today, removed=removed)
    for term, why in adds:
        stt.change(row, term, "on", "auto", f"generated: {why}", today.isoformat())
    return [f'{head}: + "{term}" ({why})' for term, why in adds] or [f"{head}: nothing to add "
                                                                     f"({len(stt.live(row))} terms on)"]


def row_by_id(rid):
    row = next((r for r in rows if str(r["id"]) == str(rid)), None)
    if row is None:
        sys.exit(f"no search {rid}; see searches.py list")
    return row


# 0.98.0, the run's Gmail query (mail-query): the words of a job-search mail, and the subjects of alert mails from job
# sites with no saved row (lesson of 14 Dec 2026: such alerts stayed unread and their leads unscreened).
MAIL_KEYWORDS = ("interview", "availability", "application", "assessment")
MAIL_SUBJECTS = ("job matches", "new vacancies", "new offers", "job alert", "jobs for you")
# A row's from: sender, never a "-from:me"; a group "from:(a@x OR b@y)" gives each.
SENDER = re.compile(r"(?i)(?<![-\w])from:(\([^)]*\)|[^\s()]+)")
TWO_PART_SUFFIX = ("co", "com", "org", "net", "ac", "gov")  # example.co.uk: three labels


def mail_domain(link):
    """The mail domain of a site's link: its host's last two labels, three under a two-part suffix; "" for none.
    Example: "https://boards.greenhouse.io/acme" -> "greenhouse.io"."""
    try:  # a link that is no text, or no URL (a bad port): no domain
        host = (urllib.parse.urlparse(link.strip()).hostname or "").removeprefix("www.")
    except (AttributeError, ValueError):
        return ""
    parts = [p for p in host.split(".") if p]
    if len(parts) < 2:
        return ""
    keep = 3 if len(parts) >= 3 and parts[-2] in TWO_PART_SUFFIX and len(parts[-1]) == 2 else 2
    return ".".join(parts[-keep:])


MAIL_ID = re.compile(r"[A-Za-z0-9_-]{6,64}")  # a Gmail message id, as the connector gives it


def mail_state():
    """0.99.0: the mail step's own state in the searches file, {"last": "YYYY-MM-DD", "pending": [message ids]}:
    the day the last completed mail check started, and the mails it matched and left unhandled (searches.py
    mail-done). Another shape reads as none. Example: {"last": "2026-12-14", "pending": ["18c2f0a1b2c3d4e5"]}."""
    state = data.get("mail") if isinstance(data.get("mail"), dict) else {}
    last = str(state.get("last") or "")
    try:
        datetime.date.fromisoformat(last)
    except ValueError:
        last = ""
    pending = [str(i) for i in state.get("pending") or [] if MAIL_ID.fullmatch(str(i))] \
        if isinstance(state.get("pending"), list) else []
    return last, pending


def mail_query():
    """The run's one Gmail query: -from:me, the three labels left out, after: the later of GMAIL_SINCE and the day
    before the last completed mail check's day (0.99.0, Cenk 15 Dec 2026: each check starts where the last one
    ended, never before GMAIL_SINCE; the day before: 0.101.0, Gmail reads a date as Pacific time), and any of the keywords, the alert subjects, each saved alert row's from: sender and each LOGINS
    site's mail domain, each once. The mails an earlier check left pending, whatever their date, follow on a second
    line, "pending: <id> ...", each read by its id. No sender is written into the plugin: they come from the person's
    own rows."""
    labels = [env.get(k) or d for k, d in (("GMAIL_DONE_LABEL", "cenk-jobs/Done"),
                                           ("GMAIL_WAITING_LABEL", "cenk-jobs/Waiting"),
                                           ("GMAIL_READ_LABEL", "cenk-jobs/Read"))]
    head = ["-from:me"] + [f'-label:"{x}"' for x in labels]
    floors = []
    # The last check's day less one: Gmail reads a date-only after: as midnight Pacific time, so a check begun that
    # morning east of it would miss the mails between its start and that midnight; the labels leave handled ones out.
    for value, back in (((env.get("GMAIL_SINCE") or "").strip(), 0), (mail_state()[0], 1)):
        try:
            floors.append(datetime.date.fromisoformat(value) - datetime.timedelta(days=back))
        except ValueError:
            pass  # empty, or no date (check_setup names GMAIL_SINCE)
    if floors:
        head.append("after:" + max(floors).strftime("%Y/%m/%d"))
    else:  # 0.99.0: said on stderr
        print("mail-query: no date floor: GMAIL_SINCE is not a date in job-search.env and no mail check is recorded: "
              "every matching mail, of any age", file=sys.stderr)
    anyof = list(MAIL_KEYWORDS) + [f'subject:"{s}"' for s in MAIL_SUBJECTS]
    for r in rows:
        if r.get("alert") and not (r.get("off") or r.get("gone")):
            for found in SENDER.findall(str(r.get("gmail") or "")):
                anyof += [f"from:{m.lower()}" for m in found.strip("()").split() if m.upper() != "OR"]
    logins = []
    if env.get("LOGINS") and os.path.isfile(env.path("LOGINS")):
        try:
            stored = recordlib.read_json(env.path("LOGINS"))
            logins = stored.get("logins") if isinstance(stored, dict) else []
        except (OSError, ValueError) as e:
            print(f"mail-query: LOGINS not read ({type(e).__name__}): no site domains", file=sys.stderr)
    for r in logins if isinstance(logins, list) else []:
        domain = mail_domain(r.get("link")) if isinstance(r, dict) and r.get("kind", "site") != "connector" else ""
        if domain:
            anyof.append(f"from:{domain}")
    return " ".join(head) + " (" + " OR ".join(dict.fromkeys(anyof)) + ")"


cmd = args[0]
if cmd == "release" and len(args) == 3:
    # A held title (0.88.0): its count from 0, fetched again at the next run.
    row = next((r for r in rows if str(r["id"]) == args[1]), None)
    if row is None or args[2] not in held_titles(row):
        sys.exit(f'release <id> "<title>": search {args[1]} holds no title {args[2]!r} (searches.py list names them)')
    row["no_page"].pop(args[2])
    if not row["no_page"]:
        row.pop("no_page")
    save(data)
    print(f'released: search {row["id"]} "{args[2]}": fetched again at the next run')
    sys.exit(0)
if cmd in ("hold", "release") and len(args) > 1 and args[1] not in SOURCES and args[1] not in holds:
    sys.exit(f"source is one of {', '.join(SOURCES)}: got {args[1]!r}")  # a hold under another name holds nothing
if cmd == "no-page":
    # A Remote Rocketship row's titles with no page in one run (0.88.0): counted once a run (the run's start), two in
    # a row hold the title; one not named and not held came back: dropped. Example: run 1 "principal engineer" 1
    # run; run 2 again: held.
    row = next((r for r in rows if len(args) >= 3 and str(r["id"]) == args[1]), None)
    if row is None or row.get("source") != "remoterocketship":
        sys.exit('no-page <id> <run start> ["<title>" ...]: a Remote Rocketship row (searches.py list)')
    try:
        datetime.datetime.fromisoformat(args[2][:19])
    except ValueError:
        sys.exit(f"no-page takes the run's start, YYYY-MM-DDTHH:MM[:SS]: got {args[2]!r}")
    titles = [t.strip() for t in args[3:] if t.strip()]
    kept = row.get("no_page") if isinstance(row.get("no_page"), dict) else {}
    now = {t: v for t, v in kept.items() if t in titles or (isinstance(v, dict) and v.get("held"))}
    held_now = []
    for t in titles:
        mark = dict(now.get(t) or {}) if isinstance(now.get(t), dict) else {}
        if mark.get("run") != args[2]:
            mark.update(runs=int(mark.get("runs") or 0) + 1, run=args[2])
        if mark["runs"] >= 2 and not mark.get("held"):
            mark["held"] = today.isoformat()
            held_now.append(t)
        now[t] = mark
    if now != kept:
        if now:
            row["no_page"] = now
        else:
            row.pop("no_page", None)
        save(data)
    for t in titles:
        print(f'held: search {row["id"]} "{t}": no Remote Rocketship page in 2 runs in a row: not fetched; ask the '
              "person" if t in held_now else f'search {row["id"]} "{t}": no page in {now[t]["runs"]} run'
              + ("s" if now[t]["runs"] > 1 else "") + ("" if not now[t].get("held") else " (held)"))
    sys.exit(0)
if cmd == "hold":
    if len(args) != 3 or not args[1].strip() or not args[2].strip():
        sys.exit('hold <source> "<cause>"')
    holds[args[1]] = {"cause": args[2].strip(), "since": today.isoformat()}
    data["holds"] = holds
    save(data)
    print(f"held: {args[1]}: {args[2].strip()}; tell the person now, in the chat and on the Questions page")
elif cmd == "release":
    if len(args) != 2:
        sys.exit("release <source>")
    if holds.pop(args[1], None) is None:
        print(f"{args[1]} was not held")
    else:
        save(data)
        print(f"released: {args[1]}: its searches are due again")
elif cmd == "add":
    made_terms = "--generated" in args[2:]  # 0.89.0: its terms from the master record, none asked
    if made_terms:
        args.remove("--generated")
        if len(args) < 2 or any("=" not in a for a in args[2:]):
            wrong()
        args.insert(2, "")
    if len(args) < (3 if made_terms else 4):
        sys.exit(cli.usage(__doc__, __file__))
    extra = pairs(args[3:])
    alert = extra.get("alert", "").lower() == "yes"
    if alert and not extra.get("gmail"):
        sys.exit('an alert needs gmail="<Gmail query>"')
    source = extra.get("source", "")
    if source and source not in SOURCES:
        sys.exit(f"source is one of {', '.join(SOURCES)}: got {source!r}")
    if extra.get("tag") and source != "jobicy":
        sys.exit("tag=<tags> is Jobicy's: its pages by tag")
    if source and source != "linkedin" and source not in FEEDS and not extra.get("board"):
        sys.exit(f'a {source} search needs board=<the board name in its address>')
    if extra.get("mode") and extra["mode"] not in MODES:
        sys.exit(f"mode is one of {', '.join(MODES)}: got {extra['mode']!r}")
    if extra.get("every") and not (extra["every"].isdecimal() and int(extra["every"]) >= 1):
        sys.exit(f"every is a number of days: got {extra['every']!r}")
    if extra.get("region") and (extra["region"] not in REGIONS or source not in ("greenhouse", "lever")):
        sys.exit(f"region is {', '.join(REGIONS)}, for a greenhouse or lever board: got {extra['region']!r}")
    if source and not args[2].strip() and not env.get("ROLE_TERMS") and not made_terms:
        sys.exit("a script search needs terms (a title must hold one), or ROLE_TERMS in job-search.env")
    next_id = max([r["id"] for r in rows], default=0) + 1
    new_row = {"id": next_id, "site": args[1], "query": args[2], "alert": alert, "gmail": extra.get("gmail", ""),
               "every_days": int(extra.get("every") or (7 if source in WEEKLY else 1)), "added": today.isoformat(),
               "last_checked": "", "last_found": None, "method": "script" if source else "agent",
               **{k: extra[k] for k in ("note", "source", "board", "place", "employer", "mode", "tech", "tag", "region")
                  if extra.get(k)}}
    said = []
    if made_terms:
        made = record_terms()
        said = [from_line(made)] + generate_into(new_row, made)
        if not stt.live(new_row):
            sys.exit(f"no term from the record for {args[1]} (no CV version title, past role or skill gives one, and "
                     f'no ROLE_TERMS): nothing written; searches.py add "{args[1]}" "<terms>" ... names them')
    rows.append(new_row)
    save(data)
    print("\n".join(said + [f"{next_id} {args[1]} {new_row['query']}"]))
elif cmd == "import":
    # A profile in the search experiment's shape: {"linkedin": [{location, remote, queries}], "boards": [{source,
    # board, site|employer} or the path of a JSON list of them], "feeds": [names]}. A row already saved is kept.
    if len(args) != 2:
        sys.exit("import <profile.json>")
    try:
        with open(args[1], encoding="utf-8-sig") as f:
            profile = json.load(f)
    except (OSError, ValueError) as problem:
        sys.exit(f"import: cannot read {args[1]}: {fault(problem)}")
    if not isinstance(profile, dict):
        sys.exit(f'import: {args[1]} is no profile (a JSON object: "linkedin", "boards", "feeds")')
    have = {(r.get("source"), (r.get("board") or "").lower(), jsenv.plain(r.get("query") or ""),
             jsenv.plain(r.get("place") or "")) for r in rows}
    added = []

    def row_of(site, query, **more):
        key = (more.get("source"), (more.get("board") or "").lower(), jsenv.plain(query),
               jsenv.plain(more.get("place") or ""))
        if key in have:
            return
        have.add(key)
        rows.append({"id": max([r["id"] for r in rows], default=0) + 1, "site": site, "query": query, "alert": False,
                     "gmail": "", "every_days": 7 if more.get("source") in WEEKLY else 1, "added": today.isoformat(),
                     "last_checked": "", "last_found": None, "method": "script", **{k: v for k, v in more.items() if v}})
        added.append(f"{rows[-1]['id']} {site} | {query or '(ROLE_TERMS)'}")

    for block in profile.get("linkedin", []):
        for q in block.get("queries", []):
            row_of(f"LinkedIn {block.get('location', '')}".strip(), q, source="linkedin",
                   place=block.get("location", ""), mode="remote" if block.get("remote") else "any")
    boards = []
    for b in profile.get("boards", []):
        if isinstance(b, str):
            path = b if os.path.isabs(b) else os.path.join(os.path.dirname(os.path.abspath(args[1])), b)
            if not os.path.isfile(path):
                print(f"boards file not found, skipped: {b}")
                continue
            try:
                with open(path, encoding="utf-8-sig") as f:
                    got = json.load(f)
            except (OSError, ValueError) as problem:
                sys.exit(f"import: cannot read the boards file {b}: {fault(problem)}")
            boards += got.get("searches", []) if isinstance(got, dict) else got if isinstance(got, list) else []
        else:
            boards.append(b)
    for b in boards:
        if not isinstance(b, dict):
            continue
        if b.get("source") in SOURCES and b.get("source") not in FEEDS and b.get("source") != "linkedin" and b.get("board"):
            name = b.get("employer") or b.get("site") or b["board"]
            row_of(name, b.get("query") or "", source=b["source"], board=b["board"], employer=name,
                   region=b.get("region") if b.get("region") in REGIONS else "")
    for feed in profile.get("feeds", []):
        if feed in FEEDS:
            row_of(feed, "", source=feed, mode="remote")
    # As add: a script row needs terms or ROLE_TERMS (one with neither is skipped by every run, and stays due).
    bare = [f"{r['id']} {r['site']}" for r in rows[len(rows) - len(added):] if not terms(r.get("query"))] \
        if added and not terms(env.get("ROLE_TERMS")) else []
    if bare:
        sys.exit(f"import: {', '.join(bare)}: a script search needs terms (a query in the profile), or ROLE_TERMS in "
                 "job-search.env: nothing written")
    save(data)
    print("\n".join(added + [f"{len(added)} searches added"]))
elif cmd == "rates" and "--terms" in args:
    # Per row and term (0.89.0): the jobs found in the last 30 days by the term that found them (found.term).
    opts = parsed(args[1:], ("id", "?"), flags=("--terms",))
    pick = rows if opts.id is None else [row_by_id(opts.id)]
    st = jobstore.open(env)
    stat = stt.stats(st.jobs("all"), lambda j: st.held_prep(j, True), today)
    since = (today - datetime.timedelta(days=stt.WINDOW)).isoformat()
    print(f"the jobs found since {since} ({stt.WINDOW} days), by the term that found them; one with no found.term "
          'counts for its row as "(no term)"')
    for r in pick:
        sid, entries = str(r["id"]), stt.states(r)
        on = [k for k, e in entries.items() if e["state"] == "on"]
        more = sorted(t for s, t in stat if s == sid and t and t not in on)
        keys = on + more + ([""] if (sid, "") in stat else [])
        if not keys:  # no term of its own (ROLE_TERMS) and no job found
            print(f"{sid} {r['site']} | (ROLE_TERMS) | no job found")
        for k in keys:
            label = f'"{k}" ({entries[k]["state"]})' if k in entries else f'"{k}" (no term of the row)' if k \
                else "(no term)"
            print(f"{sid} {r['site']} | {label} | {stt.line(stat.get((sid, k)) or stt.counter())}")
elif cmd == "rates":
    # Real fits only (the funnel's high or normal grade), never a cheaper judge's: a row's rate is real fits per
    # posting the funnel screened. ASK_AFTER screened with no fit is a question for the person, never dropped alone.
    st = jobstore.open(env)
    jobs = st.jobs("all")
    per = {}
    for j in jobs:
        sid = str(j.get("search") or "")
        if not sid:
            continue
        p = st.held_prep(j, True)  # a summary row's prep from its detail or prep file (0.74.0); an unsplit row's own
        c = per.setdefault(sid, {"found": 0, "screened": 0, "fits": 0})
        c["found"] += 1
        if p:
            c["screened"] += 1
            if p.get("grade") in ("high", "normal") or str(p.get("reason") or "").startswith("not a high fit"):
                c["fits"] += 1
    ask = []
    for r in rows:
        c = per.get(str(r["id"]), {"found": 0, "screened": 0, "fits": 0})
        rate = f"{100 * c['fits'] // c['screened']}%" if c["screened"] else "-"
        print(r["id"], r["site"], "|", r.get("query") or "(ROLE_TERMS)", "| found", c["found"], "| screened",
              c["screened"], "| real fits", c["fits"], "|", rate)
        if c["screened"] >= ASK_AFTER and not c["fits"]:
            ask.append(f"{r['id']} {r['site']} | {r.get('query') or '(ROLE_TERMS)'}: {c['screened']} screened, 0 real fits")
    print("ask the person whether to drop (questions.py add general):", "; ".join(ask) or "none")
elif cmd == "list":
    for r in rows:
        print(r["id"], r["site"], "|", r["query"], "| alert" if r["alert"] else f"| every {r['every_days']} days",
              "|", r.get("method", "agent"), "| last", r["last_checked"] or "never",
              *(["| geo", r["geo"]] if r.get("geo") else []),
              *(["| gone since", r["gone"]] if r.get("gone") else []), *(["| off since", r["off"]] if r.get("off") else []),
              *[f'| held: "{t}" since {since}' for t, since in sorted(held_titles(r).items())],
              *(["|", r["note"]] if r.get("note") else []))
elif cmd == "due" and "--json" in args:
    # --since <date[Thh:mm]>: a script search read since then counts as due too, so a window given by hand reaches it.
    if "--since" in args and args.index("--since") + 1 >= len(args):
        sys.exit("due --json --since <YYYY-MM-DD[THH:MM]>")
    since = args[args.index("--since") + 1] if "--since" in args else ""
    again = lambda r: (since and r.get("method") == "script" and not r.get("gone") and not r.get("off")  # noqa: E731
                       and (r.get("last_checked") or "") >= since)
    outside = scope_check()
    # ASCII: the caller reads it on any code page (an accented letter as its JSON escape).
    print(json.dumps([r for r in rows if (is_due(r) or again(r)) and not outside(r) and r.get("source") not in holds]))
elif cmd == "due":
    # 0.64.0: a "held:" or "outside the scope:" line is printed whole at the day's first due, and at a later one only
    # when it is new or changed; the others are one counts line. The lines of the last due are kept as
    # export_dashboard.py --check keeps its own (seen_lines, keep_seen), in searches-due.json beside the tracker.
    # --all: every line, and nothing kept.
    import export_dashboard as xd
    every = "--all" in args
    if not rows:
        print("no saved search: add one per site and query (searches.py add; searches.py sites lists the tracker's sites)")
    outside = scope_check()
    out = []  # (kind, line): "held", "outside" or "" for a due row's line
    for source, h in sorted(holds.items()):
        out.append(("held", f"held: {source} since {h.get('since', '?')}: {h.get('cause', '?')}: its searches wait for "
                            f"the person's fix or skip (searches.py release {source})"))
    for r in filter(is_due, rows):
        if r.get("source") in holds:
            continue
        if outside(r):
            out.append(("outside", f"outside the scope: {r['id']} {r['site']} ({r.get('place', '')}): ask the person "
                                   f"to turn it off (searches.py every {r['id']} off) or keep it (searches.py scope-ok "
                                   f"{r['id']})"))
            continue
        how = f"gmail: {r['gmail']}" if r["alert"] else f"script: {r['source']}" if r.get("method") == "script" else "no alert"
        out.append(("", " ".join(str(x) for x in (r["id"], r["site"], "|", r["query"], "|", how, "| last",
                                                    r["last_checked"] or "never"))))
        for t, since in sorted(held_titles(r).items()):  # 0.88.0: a title with no page in two runs, not fetched
            out.append(("held", f'held: search {r["id"]} "{t}" since {since}: no Remote Rocketship page in 2 runs in a '
                                f'row; the Questions page asks the person (searches.py release {r["id"]} "{t}")'))
    state = os.path.join(jobstore.records_dir(env), "searches-due.json") if env.get("TRACKER") else ""
    now = datetime.datetime.now()
    kept = None if every or not state else xd.seen_lines(env, today.isoformat(), state)
    known = set(kept or [])
    quiet = {"held": 0, "outside": 0}
    for kind, line in out:
        if kind and line in known:
            quiet[kind] += 1
        else:
            print(line)
    if any(quiet.values()):
        print(", ".join(f"{label} {quiet[kind]}" for kind, label in (("held", "held"), ("outside", "outside the scope"))
                        if quiet[kind]) + ": searches.py due --all")
    if state and not every:
        xd.keep_seen(env, now, [line for kind, line in out if kind], kept, state)
elif cmd == "every":
    # every <id|source> <days|off>: how often a row is read; by source, every row of it (example: every greenhouse 7).
    # off: never due again, kept for its history; a number turns it back on.
    if len(args) != 3 or not (args[2] == "off" or args[2].isdecimal() and int(args[2]) >= 1):
        sys.exit("every takes <search id or source> <days|off>")
    hit = [r for r in rows if str(r["id"]) == args[1] or r.get("source") == args[1]]
    if not hit:
        sys.exit(f"no search with id or source {args[1]!r}; see searches.py list")
    for r in hit:
        if args[2] == "off":
            r["off"] = today.isoformat()
        else:
            r["every_days"] = int(args[2])
            r.pop("off", None)
    save(data)
    print(f"{len(hit)} searches off" if args[2] == "off" else f"{len(hit)} searches read every {args[2]} days")
elif cmd == "scope-ok":
    # scope-ok <id>: the person keeps a row outside the scope; it is due again and never named outside it.
    hit = [r for r in rows if len(args) == 2 and str(r["id"]) == args[1]]
    if not hit:
        sys.exit("scope-ok takes a search id; see searches.py list")
    hit[0]["scope_ok"] = today.isoformat()
    save(data)
    print(f"{hit[0]['id']} {hit[0]['site']}: kept outside the scope")
elif cmd == "set":
    # set <id> geo=<digits>: a LinkedIn row's place id (0.88.0): its search address asks geoId=<id>, since the signed-in
    # search page takes no place name. Found once in Chrome by the reader agent (references/sites/linkedin-search.md).
    hit = [r for r in rows if len(args) == 3 and str(r["id"]) == args[1]]
    if not hit:
        sys.exit("searches.py set <id> geo=<digits>; see searches.py list")
    key, _, value = args[2].partition("=")
    if key != "geo":
        sys.exit(f"set takes geo=<digits>: got {args[2]!r}")
    if value and not re.fullmatch(r"[0-9]+", value):
        sys.exit(f"geo is LinkedIn's id of a place, digits only, or empty to clear it: got {value!r}")
    if hit[0].get("source") != "linkedin":
        sys.exit(f"search {hit[0]['id']} {hit[0]['site']} is no LinkedIn search: geo is LinkedIn's place id")
    # 0.99.0: geo= clears it (a page that showed another place): the next plan looks the place up again (needs geo).
    if value:
        hit[0]["geo"] = value
    else:
        hit[0].pop("geo", None)
    save(data)
    print(f"{hit[0]['id']} {hit[0]['site']}: geo {value or 'cleared: needs geo at the next plan'}")
elif cmd == "query":
    # query <id> "<terms>": the row's terms, replaced (comma-separated; a script row needs at least one, or ROLE_TERMS).
    # 0.89.0: through the terms' state (searchterms.replace): left out is removed by the person; by=auto (suggest's
    # commands) retired. A held title (no_page) of a term left out has no count (0.88.0), held or not.
    hit = [r for r in rows if len(args) >= 3 and str(r["id"]) == args[1]]
    if not hit:
        sys.exit('query takes a search id and its new terms: query <id> "<terms>"; see searches.py list')
    how = pairs(args[3:])
    if len(how) != len(args[3:]) or (how and (set(how) != {"by", "reason"} or how["by"] != "auto"
                                               or not how["reason"].strip())):
        wrong()  # 0.89.0: before, any word after the terms was refused in one line, exit 1
    if hit[0].get("method") == "script" and not terms(args[2]) and not env.get("ROLE_TERMS") \
            and not stt.live(hit[0]):  # a row with terms: searchterms.last names why (it keeps one)
        sys.exit("a script search needs terms (a title must hold one), or ROLE_TERMS in job-search.env")
    try:
        stt.replace(hit[0], [t for t in args[2].split(",") if t.strip()], "auto" if how else "person",
                    how.get("reason", "").strip(), today.isoformat())
    except stt.Fault as problem:
        sys.exit(f"search {hit[0]['id']}: {problem}: nothing written")
    save(data)
    print(f"{hit[0]['id']} {hit[0]['site']}: {hit[0]['query'] or '(ROLE_TERMS)'}")
elif cmd == "suggest":
    # Remote Rocketship gave 12 of 14 fits on 19 Nov, from 2 country rows: it finds more with more countries and
    # titles. A title it does not know gives the country's generic list (collect_postings.rocketship_title_page), so
    # each row's titles are checked on its own country's page, each fit title and new country on one page,
    # SOURCE_GAP apart, at most SUGGEST_PAGES pages (about 3 minutes).
    import time
    import collect_postings as cp
    opts = dict(zip(args[1::2], args[2::2]))
    if len(args) % 2 == 0 or set(opts) - {"--days", "--from"} or not str(opts.get("--days", "30")).isdecimal():
        sys.exit("suggest [--days <n>] [--from <dir>]")
    days, from_dir, SUGGEST_PAGES = int(opts.get("--days", "30")), opts.get("--from"), 60
    if from_dir and not os.path.isdir(from_dir):  # 0.83.0: read as a folder with no saved page
        sys.exit(f"suggest --from: {from_dir} is no folder")
    REGION_BOARDS = {"eu": "european-union", "european union": "european-union", "emea": "europe",
                     "anywhere": "worldwide", "global": "worldwide", "uk": "united-kingdom", "us": "united-states",
                     "usa": "united-states"}  # each page checked 21 Nov; emea and anywhere have none

    def slug(text):  # a title's page, as collect_postings.feed_urls makes it
        return re.sub(r"[^a-z0-9]+", "-", jsenv.plain(text)).strip("-")

    def safe(text):
        """A title as a printed command holds it: letters, digits, spaces and & + . # - only, so a posting's quote,
        $ or backtick never reaches a shell. Example: 'Lead "Core" Engineer' -> "lead core engineer"."""
        return " ".join(re.sub(r"[^a-z0-9 &+.#-]", " ", jsenv.plain(text)).split())

    def title_words(title):
        """A posting title as a search term (searchterms.role_of), as a printed command holds it. Example: "Senior
        Engineering Manager, Payments (Remote)" -> "engineering manager"."""
        return safe(stt.role_of(title))

    pages = {}

    def page(board, title):
        """(state, weekly new) of one page, checked once: "title", "generic" (the list of every remote job), "none"
        (404 or no saved page), "error ..." or "unchecked" (over SUGGEST_PAGES)."""
        key = (board, slug(title))
        if key not in pages:
            text, state = None, "none"
            if from_dir:
                path = os.path.join(from_dir, f"rocketship-{key[0]}-{key[1]}.html")
                if os.path.isfile(path):
                    with open(path, encoding="utf-8-sig") as fh:
                        text = fh.read()
            elif sum(1 for s, _ in pages.values() if s != "unchecked") >= SUGGEST_PAGES:
                state = "unchecked"
            else:
                if pages:
                    time.sleep(cp.SOURCE_GAP)
                try:
                    text = cp.fetch(cp.FEED_API["remoterocketship"].format(board=key[0], slug=key[1]))
                except cp.Refused as problem:
                    state = "none" if problem.code == 404 else f"error {problem.code}"
                except OSError as problem:
                    state = f"error {type(problem).__name__}"
            weekly = None
            if text is not None:
                try:
                    data = cp.next_data(text)
                    state, weekly = ("generic" if data["generic"] else "title"), data.get("weekly")
                except ValueError:
                    state = "error: no page data"
            pages[key] = (state, weekly)
        return pages[key]

    rr = [r for r in rows if r.get("source") == "remoterocketship" and not r.get("off") and not r.get("gone")]
    boards = list(dict.fromkeys(str(r.get("board") or "").lower() for r in rr if r.get("board")))
    regions = scope_of(env)[0]
    regions = regions if regions is not None else terms(env.get("REMOTE_REGIONS"))
    countries = list(dict.fromkeys(boards + [REGION_BOARDS.get(x.lower(), slug(x)) for x in regions if slug(x)]))
    since = (today - datetime.timedelta(days=days)).isoformat()
    st = jobstore.open(env)
    jobs = st.jobs("all")
    # A summary row's prep is in its detail or prep file (0.74.0: st.held_prep; an unsplit row's own as before).
    # The found day first (searchterms.found_day): a detail file is opened only for a job inside the window.
    fits = [j for j in jobs if stt.found_day(j) >= since and st.held_prep(j, True).get("grade") in ("high", "normal")]
    known, words = {}, {}  # a title's page -> the rows that search it, and the title as a row spells it
    for r in rr:
        for t in terms(r.get("query")):
            known.setdefault(slug(t), []).append(r)
            words.setdefault(slug(t), t)
    counts = {}
    # 0.89.0: a title the person removed from a Remote Rocketship row, or one retired in the last 90 days, is never
    # suggested again (searchterms.blocked).
    blocked = {k for r in rr for k, e in stt.states(r).items() if e["state"] != "on" and stt.blocked(e, today)}
    for j in fits:
        t = title_words(j.get("title", ""))
        if t and slug(t) not in known and stt.key(t) not in blocked:
            counts[t] = counts.get(t, 0) + 1
    wanted = sorted(counts, key=lambda t: -counts[t])
    probe = (boards or countries or ["europe"])[0]
    board_of = lambda r: str(r.get("board") or probe).lower()  # noqa: E731
    # Each row's titles on its own country's page: a title one country does not know may have a page in another.
    drops = {r["id"]: [t for t in terms(r.get("query")) if page(board_of(r), t)[0] in ("generic", "none")] for r in rr}
    kept = [s for s in known if any(page(board_of(r), s)[0] == "title" for r in known[s])]
    add_titles = [t for t in wanted[:10] if page(probe, t)[0] == "title"]
    base = (kept + [slug(t) for t in add_titles])[:1]
    add_countries = [(c, page(c, base[0])[1]) for c in countries if c not in boards and base
                     and page(c, base[0])[0] == "title"]
    tech = {r.get("tech") or "" for r in rr}
    tech = tech.pop() if len(tech) == 1 else ""
    shown = lambda n: "?" if n is None else n  # noqa: E731  (a page without its weekly count)
    print(f"Remote Rocketship: {len(rr)} rows, {len(known)} titles; {len(fits)} fits in the last {days} days, "
          f"{len(wanted)} of their titles not searched; {len(pages)} pages checked")
    for r in rr:
        for t in drops[r["id"]]:
            print(f'drop: "{safe(t)}" in search {r["id"]}: no title page on {board_of(r)} '
                  f"({page(board_of(r), t)[0]}: the generic list of every remote job, or none)")
    for t in add_titles:
        print(f'add title: "{t}" ({counts[t]} fit{"" if counts[t] == 1 else "s"}; {shown(page(probe, t)[1])} new a '
              f"week on {probe})")
    for c, weekly in add_countries:
        print(f'add country: {c} ({shown(weekly)} new a week for "{safe(words.get(base[0], base[0]))}")')
    titles = [safe(words[t]) for t in kept] + add_titles
    commands = []
    for r in rr:
        mine = [safe(t) for t in terms(r.get("query")) if t not in drops[r["id"]]]
        new = [t for t in add_titles if slug(t) not in {slug(x) for x in mine}]
        if not mine + new:
            print(f"off: search {r['id']}: none of its titles has a page")
            commands.append(f"searches.py every {r['id']} off")
        elif new or drops[r["id"]]:  # 0.89.0: the plugin's change: a title it drops is retired, never removed
            commands.append(f'searches.py query {r["id"]} "{", ".join(mine + new)}" by=auto reason=suggest')
    for c, _ in add_countries:
        commands.append(f'searches.py add "Remote Rocketship {c.replace("-", " ").title()}" "{", ".join(titles)}" '
                        f"source=remoterocketship board={c} mode=remote" + (f" tech={tech}" if tech else ""))
    for line in commands:
        print(line)
    unchecked = sum(1 for s, _ in pages.values() if s == "unchecked" or s.startswith("error"))
    print(f"{len(commands)} commands; nothing was changed: each waits for the person's yes"
          + (f"; {unchecked} pages not checked (run it again later)" if unchecked else ""))
elif cmd == "terms":
    # A row's terms, each with its state (0.89.0; searchterms.py's doc): listed, the person's add and remove, the
    # plugin's retire, and the generator.
    opts = parsed(args[1:], ("target", "?"), ("action", "?"), ("term", "?"), ("more", "*"),
                  flags=("--all", "--generate", "--apply"))
    more = pairs(opts.more)
    if opts.generate:
        if bool(opts.all) == bool(opts.target) or opts.action or opts.term or opts.more:
            wrong()
        targets = [r for r in rows if not (r.get("off") or r.get("gone") or r.get("alert"))] if opts.all \
            else [row_by_id(opts.target)]
        if not opts.all and targets[0].get("alert"):
            sys.exit(f"search {targets[0]['id']} is an email alert: its terms are the alert's own")
        made = record_terms()
        said, added = [from_line(made)], 0
        for r in rows if opts.all else ():
            why = "an email alert" if r.get("alert") else "gone" if r.get("gone") else "off" if r.get("off") else ""
            if why:
                said.append(f"search {r['id']} {r.get('site') or ''}: left out ({why})")
        for r in targets:
            work = copy.deepcopy(r)
            before = stt.live(work)
            said += generate_into(work, made)
            added += len(stt.live(work)) - len(before)
            if opts.apply:
                r.clear()
                r.update(work)
        if opts.apply and added:
            save(data)
        print("\n".join(said + [f"{added} terms added, each on by auto" if opts.apply else
                                f"{added} terms to add; nothing written (--apply adds them, each on by auto)"]))
        sys.exit(0)
    if opts.all or opts.apply or not opts.target or opts.action not in (None, "add", "remove", "retire") \
            or (opts.action is None) != (opts.term is None) \
            or len(more) != len(opts.more) or (opts.action in (None, "remove") and more) \
            or (opts.action == "retire" and (set(more) != {"reason"} or not more["reason"].strip())) \
            or (opts.action == "add" and more and (set(more) != {"by", "reason"} or more["by"] != "auto"
                                                   or not more["reason"].strip())):
        wrong()
    row = row_by_id(opts.target)
    if opts.action is None:
        entries = stt.states(row)
        print(f"search {row['id']} {row['site']} ({stt.shape_of(row)[2]}): {len(stt.live(row))} terms on"
              + ("" if entries else "; none of its own: it searches ROLE_TERMS"))
        for k, e in entries.items():
            print(f'{row["id"]} "{k}": {e["state"]}, by {e["by"]}' + (f", since {e['since']}" if e["since"] else "")
                  + (f": {e['reason']}" if e["reason"] else ""))
        sys.exit(0)
    state = {"add": "on", "remove": "removed", "retire": "retired"}[opts.action]
    by = "auto" if opts.action == "retire" or more.get("by") == "auto" else "person"
    try:
        was = copy.deepcopy(row)
        if state == "on":  # a row with no terms of its own searches ROLE_TERMS: its own first, as --generate
            stt.seeded(row, terms(env.get("ROLE_TERMS")), today.isoformat(), stt.removed_terms(rows, row.get("source")))
        done = stt.change(row, opts.term, state, by, more.get("reason", "").strip(), today.isoformat()) or row != was
    except stt.Fault as problem:
        sys.exit(f"search {row['id']}: {problem}: nothing written")
    if done:
        save(data)
    print(f'search {row["id"]} "{stt.key(opts.term)}": {state}, by {by}' + ("" if done else " already")
          + f"; its query: {row.get('query') or '(ROLE_TERMS)'}")
elif cmd == "rules":
    # rules learn "<word>" (0.105.0): the person's yes to a title rule refine proposes now: into "no", with its numbers.
    word = stt.key(parsed(args[2:], ("word", None)).word)
    try:
        raw, rules_at, rules_base = stt.read_rules(env)
    except stt.Fault as problem:
        sys.exit(str(problem))
    if raw is None:
        sys.exit(f"no title rules at {recordlib.shown(env, rules_at)}: none to learn into (searches.py rules --write)")
    st = jobstore.open(env)
    jobs = st.jobs("all")
    said = []
    keep, named = title_guards(jobs, made_terms(said))
    for line in said:  # the master record could not be read: its roles and skills are not guarded
        print(line, file=sys.stderr)
    try:
        new = stt.propose(raw, rows, jobs, lambda j: st.held_prep(j, True), today, keep, named, most=None)[0]
    except stt.Fault as problem:
        sys.exit(f"title rules: {problem}")
    hit = next((x for x in new if jsenv.plain(x[0]) == jsenv.plain(word)), None)
    if hit is None:
        sys.exit(f'not proposed now: "{word}" (searches.py refine shows the proposals)')
    w, kind, n, p = hit
    stt.add_rule(raw, w, kind, n, today.isoformat(), 0, p)
    stt.save_rules(env, rules_at, raw, rules_base)
    print(f'learned: the title rule "{w}" ({kind}, {n} judged, none good, p {p:.2g}): in "no"')
elif cmd == "refine":
    # After the fit results are recorded (0.89.0; the searches.py docstring says what changes): a term's results in
    # 30 days retire it or keep it; a title word clearly worse than the rest is proposed (0.105.0), never written.
    opts = parsed(args[1:], flags=("--apply",))
    st = jobstore.open(env)
    jobs = st.jobs("all")
    prep_of = lambda j: st.held_prep(j, True)  # noqa: E731
    stat = stt.stats(jobs, prep_of, today)
    said, moved = [], False
    made = made_terms(said)
    keep, named = title_guards(jobs, made)  # before this run's changes
    for r in rows:
        if r.get("off") or r.get("gone") or r.get("alert"):
            continue
        for term in stt.live(r):
            c = stat.get((str(r["id"]), term))
            if not c or c["high"] + c["normal"] or stt.graded(c) < stt.GRADED_MIN:
                continue  # a good fit in 30 days, or too few graded to say: it stays
            trial = copy.deepcopy(r)
            # the term is on: never its own next; never one the person removed in a row of the source
            nxt = stt.generated(trial, made, today, budget=False, removed=stt.removed_terms(rows, r.get("source")))
            why = f"({stt.graded(c)} graded, no good fit; mostly {stt.mostly(c)})"
            if stt.live(trial) == [term] and not nxt:
                said.append(f'terms: search {r["id"]} "{term}" kept {why}: the row\'s last term, no other to try')
                continue
            if nxt:  # added first: the row never holds no term (searchterms.last)
                stt.change(trial, nxt[0][0], "on", "auto", f'generated: {nxt[0][1]}; in place of "{term}"',
                           today.isoformat())
            stt.change(trial, term, "retired", "auto", stt.why_retired(c), today.isoformat())
            r.clear()
            r.update(trial)
            moved = True
            said.append(f'terms: search {r["id"]} "{term}" retired {why} -> '
                        + (f'"{nxt[0][0]}" added' if nxt else "no untried term to add"))
    learnt = False
    try:
        raw, rules_at, rules_base = stt.read_rules(env)
        if raw is None:
            said.append(f"title rules: none at {recordlib.shown(env, rules_at)}: none proposed (searches.py rules "
                        "--write)")
        else:
            new, stale, gone = stt.propose(raw, rows, jobs, prep_of, today, keep, named)
            for word in gone:
                stt.unlearn(raw, word, today.isoformat(), "person")
                said.append(f'title rule removed by the person: "{word}" (taken out of "no"): never learned again')
            for word, kind, n, p in new:  # 0.105.0: the person's yes or no, never written here
                said.append(f'title rule proposed: "{word}" ({n} judged, none good, p {p:.2g}, {kind}): yes: '
                            f'searches.py rules learn "{word}"; no: searches.py rules remove "{word}"')
            for e, p in stale:  # asked once (--apply marks it)
                e["asked"] = today.isoformat()
                said.append(f'title rule no longer clearly worse: "{e["word"]}" ({stt.learned_numbers(e)[0]} judged '
                            f'when learned, ' + (f"p now {p:.2g}" if p is not None else "too few to test")
                            + f'): yes takes it out: searches.py rules remove "{e["word"]}"')
            learnt = bool(gone or stale)
    except stt.Fault as problem:
        said.append(f"title rules: {problem}: none proposed")
    if opts.apply and (moved or learnt):
        # One write: both files' checks first, under both locks; a refused one (STALE, exit 3) leaves neither written.
        with recordlib.locked(env, PATH, *([rules_at] if learnt else [])):
            if learnt:
                stt.rules_unmoved(env, rules_at, rules_base)
            if moved:
                save(data)
            if learnt:
                recordlib.write_file(rules_at, stt.rules_text(raw))
    print("\n".join(said or ["refine: no change"]))
    if not opts.apply and (moved or learnt):
        print("dry run: nothing written (searches.py refine --apply)")
elif cmd == "discover":
    # Board discovery: links from web searches, one per line in a file (never typed into a command). A board the
    # script reads that has no row (gone or off rows included) is printed once; any other link is left out.
    if len(args) != 3 or args[1] != "--file":
        sys.exit("discover --file <links file>")
    try:
        with open(args[2], encoding="utf-8-sig") as f:
            links = [line.strip() for line in f if line.strip()]
    except (OSError, ValueError) as e:
        sys.exit(f"discover: cannot read {args[2]}: {e}")
    have = {(r.get("source"), (r.get("board") or "").lower()) for r in rows}
    new = saved = other = 0
    for url in links:
        hit = board_of(url)
        if not hit:
            other += 1
        elif (hit[0], hit[1].lower()) in have:
            saved += 1
            regioned(hit)
        else:
            have.add((hit[0], hit[1].lower()))
            new += 1
            # A board name with a space is printed quoted, as the add line takes it: board="Acme Labs".
            print("new", hit[0], f'"{hit[1]}"' if " " in hit[1] else hit[1], url,
                  *([f"region={hit[2]}"] if hit[2] else []))
    if changed:
        save(data)
    print(f"new boards: {new}; links to saved boards: {saved}; links not on a board: {other}")
elif cmd == "done":
    row = next((r for r in rows if str(r["id"]) == args[1]), None) if len(args) > 1 else None
    if not row:
        sys.exit("no such search; see searches.py list")
    found = pairs(args[2:]).get("found")
    if found is None:  # 0.88.0: before, the search was marked read with no count
        sys.exit(cli.usage(__doc__, __file__))
    if not found.isdecimal():
        sys.exit(f"found is a number: got {found!r}")
    # Date and time: the next run's window starts here (collect_postings.py), not at the start of the day.
    row["last_checked"] = (f"{as_of}T12:00" if as_of else datetime.datetime.now().strftime("%Y-%m-%dT%H:%M"))
    row.pop("fails", None)
    row.pop("since", None)  # read whole: no window owed
    row["last_found"] = int(found) if found else None
    save(data)
    print(row["id"], row["site"], "done", row["last_checked"])
elif cmd == "owe":
    row = next((r for r in rows if str(r["id"]) == args[1]), None) if len(args) == 3 else None
    if not row:
        sys.exit("searches.py owe <id> <YYYY-MM-DDTHH:MM>; see searches.py list")
    try:
        datetime.datetime.fromisoformat(args[2][:16])
    except ValueError:
        sys.exit(f"owe takes a date, YYYY-MM-DD or YYYY-MM-DDTHH:MM: got {args[2]!r}")
    if not row.get("since") or args[2][:16] < str(row["since"])[:16]:
        row["since"] = args[2][:16]
        save(data)
    print(row["id"], row["site"], "owes the window from", row["since"])
elif cmd == "fail":
    row = next((r for r in rows if str(r["id"]) == args[1]), None) if len(args) > 2 else None
    if not row:
        sys.exit("searches.py fail <id> <code>; see searches.py list")
    row["fails"] = row.get("fails", 0) + 1 if args[2] == "404" else 0
    if row["fails"] >= 2:
        row["gone"] = today.isoformat()
    save(data)
    print(row["id"], row["site"], f"gone since {row['gone']}: the board is not found" if row.get("gone")
          else f"answered {args[2]}; it stays due")
elif cmd == "sites" and "--add" in args:
    made = None if env.get("ROLE_TERMS") else record_terms()  # 0.89.0: no ROLE_TERMS: the record's terms
    if made is not None and not made["roles"] and not made["skills"]:
        sys.exit("a script search needs terms (a title must hold one): the master record gives none (searches.py "
                 "terms --all --generate names what it read); set ROLE_TERMS in job-search.env first")
    jobs = jobstore.open(env).jobs("all")
    have = {(r.get("source"), r.get("board", "").lower()) for r in rows}
    added, excluded = [], {}
    import employerlib as el
    rule_set = el.rules(env)
    for j in jobs:
        hit = board_of(j.get("apply_url") or j.get("url") or "") or board_of(j.get("url") or "")
        if hit and (hit[0], hit[1].lower()) in have:
            regioned(hit)
        if not hit or (hit[0], hit[1].lower()) in have:
            continue
        name = j.get("company", "")
        if name and name not in excluded:
            excluded[name] = el.check_view(env, name, rule_set)["verdict"] == "exclude"
        if j.get("status") == "excluded" or excluded.get(name):
            continue  # an employer the person's rules exclude gets no search
        have.add((hit[0], hit[1].lower()))
        next_id = max([r["id"] for r in rows], default=0) + 1
        rows.append({"id": next_id, "site": j.get("company", "") or hit[1], "employer": j.get("company", ""),
                     "query": env.get("ROLE_TERMS", ""),
                     "alert": False, "gmail": "", "every_days": 7 if hit[0] in WEEKLY else 1,
                     "added": today.isoformat(), "last_checked": "",
                     "last_found": None, "method": "script", "source": hit[0], "board": hit[1],
                     **({"region": hit[2]} if hit[2] else {}),
                     **({"place": env["PLACES"]} if env.get("PLACES") else {})})
        if made is not None:
            generate_into(rows[-1], made)
        added.append(f"{next_id} {rows[-1]['site']} | {hit[0]} {hit[1]}")
    save(data)
    print("\n".join(added + [f"{len(added)} script searches added"]))
elif cmd == "sites":
    count = {}
    st = jobstore.open(env)
    for j in st.jobs() + st.archived():  # the archived jobs from the index alone (0.78.0)
        host = host_of(j.get("url") or "")
        if host and not any(covers(r, host) for r in rows):
            count[host] = count.get(host, 0) + 1
    for host, n in sorted(count.items(), key=lambda kv: (-kv[1], kv[0])):
        print(host, "|", n, "job" if n == 1 else "jobs", "| no saved search")
elif cmd == "seen":
    st = jobstore.open(env)  # the archived jobs from the index alone (0.78.0)
    known = {key_of(u) for j in st.jobs() + st.archived() for u in (j.get("url"), j.get("apply_url")) if u}
    links = args[1:]
    if links[:1] == ["--file"] and len(links) == 2:  # links from an email or a page come in a file, never through a shell
        try:
            with open(links[1], encoding="utf-8-sig") as f:  # a file saved with a BOM: its first link is a link
                links = [line.strip() for line in f if line.strip()]
        except (OSError, ValueError) as e:
            sys.exit(f"seen: cannot read {links[1]}: {type(e).__name__}")
    elif not links:  # 0.88.0: before, nothing was printed, which reads as an answer
        sys.exit(cli.usage(__doc__, __file__))
    for url in links:
        print("known" if key_of(url) in known else "new", url)
elif cmd == "mail-query":
    print(mail_query())
    if mail_state()[1]:
        print("pending: " + " ".join(mail_state()[1]))
elif cmd == "mail-done":
    # 0.99.0: a completed mail check: the day it started and the ids it left pending (the set replaced). An earlier
    # day than the one recorded, or an id that is no Gmail id: one line, nothing written.
    if len(args) < 2:
        sys.exit("mail-done <YYYY-MM-DD> [<message id> ...]: the day the completed check started, then the mails "
                 "it left pending")
    try:
        day = datetime.date.fromisoformat(args[1]).isoformat()
    except ValueError:
        sys.exit(f"mail-done takes the day the check started, YYYY-MM-DD: got {args[1]!r}: nothing written")
    bad_ids = [i for i in args[2:] if not MAIL_ID.fullmatch(i)]
    if bad_ids:
        sys.exit(f"mail-done: {bad_ids[0][:40]!r} is no Gmail message id: nothing written")
    if day > datetime.date.today().isoformat():  # a future floor would find no mail and refuse every true day
        sys.exit(f"mail-done: {day} is after today: the day the check started: nothing written")
    last, _ = mail_state()
    if last and day < last:
        sys.exit(f"mail-done: {day} is before the last check recorded, {last}: nothing written")
    # 0.101.0: and the time it ended ("at"), which the dashboard shows: every check puts the pages behind.
    data["mail"] = {"last": day, "at": datetime.datetime.now().isoformat(timespec="seconds"),
                    "pending": list(dict.fromkeys(args[2:]))}
    save(data)
    print(f"mail check: {day} recorded; {len(data['mail']['pending'])} pending")
    print(PAGES_BEHIND)
