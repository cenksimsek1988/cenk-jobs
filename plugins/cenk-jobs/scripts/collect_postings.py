"""Collect new postings without a model: every saved search with method "script" (searches.py), read from the job
board's public API or the LinkedIn pages a session saved from Chrome, filtered by its terms and places, minus what the tracker already has.

python -I collect_postings.py [--since <YYYY-MM-DD[THH:MM]>] [--out <search file>] [--add] [--linkedin <dir>]
                             [--from <dir>] [--rows <ids>] [--list]
    prints counts (0.64.0): per source the searches read and the new postings ("by source: greenhouse 2 searches
    read, 5 new"), and per reason the postings left out ("left out 14: 9 title rule, 3 seen before, 2 other
    language"); every line that asks the session to act stays whole: HELD, a search or page not read, the
    other-language filter's notice, no Remote Rocketship page, a LinkedIn or other text to save from Chrome.
    --list: also one line per new posting: company | title | place | date | link | found_by, one per posting left
    out ("left out: <id> | ..."), and one per search read, as before 0.64.0.
    --rows <id,id>: only these due searches (a widening round's new rows); a listed one not due is named, not read.
    --since: where the window starts for a search never read; default 14 days back, or the start of the last finished
    run in the usage log when that is earlier (a log that cannot be read: said in one line). A search read before
    starts at its own last read; one left due before it was ever read whole (read in part, or not read) at the
    window's start it still owes (its since, searches.py owe). Postings dated before the start's day, less one day
    of margin (a source's date is its own zone's), are left out, except (0.103.0) an older one that passes today's
    places, terms and title rules and is not in the records: from a board at any age, from a feed up to 14 days old.
    So a wider scope finds the older jobs it lets through, with no one-off read. LinkedIn's page holds its window
    alone: a row with a new term starts 14 days back (searches.py); for a new place or region, linkedin.py plan and
    this script with --since <a day 14 days back> once.
    --out: also writes the postings for workflows/screen-and-prepare.js ({cascade: true, companies: [{name, jobs:
    [{id, title, url, apply_url, location, date, found_by, found_term?, ends?, place?, person?, answers?, text_file?,
    questions_file?}]}]}): every posting that passes the cheap stages (cascade.py, 0.89.0), newest first, then the
    tracker's found jobs from earlier runs that were never prepared, whoever found them (a script, an agent, track.py
    add --file). a: an employer the records exclude is left out (employer-excluded); b: every posting's place, its
    text when saved, then its labels (place "unclear": the model stage reads it); c: the title rules, and for a
    software profile a non-software engineering discipline. A job of found_by person (a link the person sent) skips
    the place, title and requirements stages, the offer check and the employer's application limit;
    an employer the records exclude still keeps it out, with one line ("your link stays out: <id> | ..."). answers:
    a found job's stage_answers of a run it waited in (track.py sync --result), dated within FIT_CACHE_DAYS days: the
    model stages do not ask again. The full fit check takes at most MAX_NEW_PER_RUN (default 30) of them a run
    (workflow_args.py fitLimit); the rest wait (without --add, a new one past it is lost: its count is said). One
    line of the stages, "cascade: a 412>190 | b 190>120 | c 120>45 (5 wait)", and in an open run one usage-log row a
    stage (c's waiting: the LinkedIn remote postings with no text saved).
    found_term: the term whose page returned it (a source searched per term), else the row's term its title holds;
    ends: its end date (Himalayas' expiryDate, the page's JSON-LD validThrough, else a date its text gives after
    "apply by", "closing date" or "deadline").
    --add: also adds every new posting to the tracker (track.py add <id> ... found_by=<source> date=<date>
    found_term=<term> ends=<date>); one left out is skipped with its sentence and the reason code beside it (track.py
    end --file; example: "repost of J7" -> repost, detail J7; a location -> location; an employer the records exclude
    -> employer-excluded; one that matches no kind -> other).
    --linkedin <dir>: the LinkedIn rows' pages, read in the person's signed-in Chrome (linkedin.py plan,
    references/sites/linkedin-search.md): <dir>/<row id>.json, {"place": <the place the page showed>, "geo": <its
    geoId>, "postings": [{title, company, place, date, url or id, text}]} (linkedin.py save writes it). A card's id
    makes the link (/jobs/view/<id>/); a title's "Selected, " before it and " (Verified job)" after it are the page's,
    not the title's. A page whose geoId is not the row's geo, or with no geo on either, whose place is not the row's
    (collect_postings.same_place), is not read: one line, it stays due. A LinkedIn row without its file is not read
    and stays due; no script reads LinkedIn.
    --from <dir>: reads each source's answer from <dir>/<source>-<board>.json (linkedin-search.json for every
    LinkedIn row, -p2 and -p3 for a feed's next pages; <source>-<board>.status holding an HTTP code answers with
    that error) instead of the web; tests.
Only searches due today are read (searches.py due), and each is marked read (searches.py done <id> found=<n>); with
--since, also a script search read since then, again over the window given (seen: a search read at 01:00 was not
read again with --since 00:00).
A search row: site, employer (for a board: the employer's name, which names every posting; without it, the site
without a trailing "jobs" or "careers"), query (terms, comma-separated: a
title must hold one; empty: ROLE_TERMS from job-search.env; neither: the search is skipped and stays due; a row that
searches by them, LinkedIn, Himalayas, Remotive or Workable search, Remote Rocketship or Jobicy with tag=, needs no
term in the title when the title rules name an engineering word, need: those rules filter it; ROW_TERMS=filter in
job-search.env keeps every row's terms as its title filter), source,
board (the name in the board's address; for linkedin: none), place (terms, comma-separated: the place must hold one;
empty: PLACES from job-search.env, else any place). A place in NOT_PLACES never passes, also inside an accepted
country ("Turin, Italy" with NOT_PLACES=Turin); carried postings pass the same places check. Each posting of the
search file gets the pay of its city, else of its country, from PAY_TABLE (career_view.py pay) when the table has it.
A remote posting passes only when its place also holds one of the search's places or one of
REMOTE_REGIONS (job-search.env), or reads just "Remote". Example: "Remote, EU" passes with REMOTE_REGIONS=EU;
"Remote, US" does not. A board's own remote flag (Ashby, Lever, Workable, SmartRecruiters) makes the place
"Remote - <place>", and a place that names only a region ("EMEA", "Europe") is checked as a remote one. Every place
a board names counts (Ashby's secondary locations, Lever's allLocations, Greenhouse's offices): the first that
passes is the posting's place.
Example: searches.py add "Acme jobs" "engineer, architect" source=greenhouse board=acme place="Rome, Italy".
A board row takes every open posting of the board, whatever its date; from its second read on, one from before its last
read counts only when it is new and passes (0.103.0; a feed's answer: 14 days back). The posting text a
source's answer carries (Greenhouse, Lever, Ashby, We Work Remotely; 0.82.0: the description of Himalayas, Himalayas
search, Workable search, Remotive, RemoteOK, Arbeitnow, Jobicy's jobDescription; never a summary, nor a text under
fetch_jd.py's MIN_TEXT), and a LinkedIn remote posting's text
read for its remote check, is saved in POSTINGS_DIR as <id>.md for each posting that goes to the funnel, once, and
passed as its text_file. With --add every new posting's text is kept so, also one left out (its place, a repeat, an
excluded employer; 0.104.0): one no answer carried is read from its own page at the run's end, LEFT_TEXTS at most;
LinkedIn and a page only Chrome reads are counted, never read. Example: "ad texts of left-out postings: 12 kept, 3
only Chrome reads". A posting left out before the tracker (the row's terms or places, the title rules, Remote
Rocketship's level or language) has no job and no text: with --add it is one line of drops.jsonl beside TRACKER for
DROP_DAYS days (its fields: log_drops). A Greenhouse posting's form is saved beside it as <id>.questions.json and
passed as its questions_file (fetch_jd.py --help: its fields): from the job's own JSON the location check reads
(with ?questions=true, no other call), or by fetch_jd.py --posting for an unread job; only a form read in this run
is passed, and one that cannot be read writes no file. Example: "2 posting forms saved for the fit check
(Greenhouse)".
A row's own place narrows the person's places, never widens them: a posting that is not remote must also be in one
of PLACES (or the scope's any_mode_places). Example: a LinkedIn row "Berlin" with PLACES=Rome, Italy passes nothing
from a Berlin office.
The offer check (0.102.0, offers.py) runs after the place and the title: a posting proven the same offer as one applied
to, declined, skipped for fit or already in the tracker is left out ("applied to before: P1 | ... | repost of R1"); one
that only may be goes on, and is compared again after the fit check (track.py sync) and before sending (track.py brief).
With --add, OFFERS gets each new posting's job numbers, team and offer.
Feeds, 3 s apart per source; a 429 is tried once more after 20 s; 2 refusals (429) in a row hold the source
(searches.py hold): a "HELD" line, for the session to tell the person at once in the chat and on the Questions page;
its searches wait until release. A search read in part (a later page not read) keeps the pages read and stays due:
"search 12 Remotive: read in part (HTTP 429); it stays due"; its 429 counts as a refusal. An answer that is no
source's JSON costs its own row only. A row with region=eu (searches.py board_of) is read from the board's EU API;
SmartRecruiters page by page to its totalFound. While it runs, stderr gets one line per source as its first search starts
("reading himalayas-search: 3 searches (2 of 5 sources)") and one per 429 wait. New
sources: remoterocketship (board=<country slug>, a term is a title slug, optional tech=<stack>; the 20 newest per
page, so daily), himalayas-search (board=<country>; up to 3 pages a term while a page holds postings of
the last 14 days; discovery only: apply_url is left empty with an apply_note, the fit check finds the employer's own
page; the himalayas feed too), workable-search (remote postings; kept only with a place or region of the person's),
weworkremotely (board=<category>, else the whole feed; its region is the place), jobicy with tag=<tags> (one page per
region and tag). Before the funnel, each posting's own page is read (LOCATION_CHECKS a run, default
60; Ashby and Greenhouse from their APIs): one whose every place is outside the person's places, that must be based
in another country, or works US hours is left out ("some overlap with US hours" is no reason; a list of places
counts whole: "Remote - India / Europe" passes with Europe; "Turin, Italy" is one place; a word the check cannot name
as a place, such as "Remote-First" or "located in CET", says nothing). A found job in the tracker that no
script found (added by hand, from a file, by an agent) is never left out by its place label: the fit check reads
where the posting itself hires. A "team lead" title needs an
engineering word. A job the last fit check could not read ("unread" in the tracker) gets its text saved (fetch_jd.py
--posting) and passed as text_file; one whose text could not be saved (a page drawn by script) is named in a "no text
saved" line, for the session to save from Chrome. A job track.py reopen set back to found joins the funnel too, from
its "reopened" day.
Remote Rocketship: a title or stack with no page (404) is skipped with one line; the row fails only when every page
does. A posting's place is the countries it hires in (its locationCountries, else location), not the board's; one
whose required language the master record does not list is left out, counted in one line.
LinkedIn: one page per search, read in Chrome (linkedin.py plan gives each row's address: the row's terms, else
ROLE_TERMS, joined with OR, over the window since its start, newest first); each posting's text comes from the
list's detail view and is saved as its text file. A board that answers 404 twice is marked gone (searches.py fail).
found_by is script:<source>:<board>; the run report counts script and agent finds apart.
The order, in which the funnel is filled too: company boards and remote feeds (remotive, remoteok, jobicy,
himalayas, arbeitnow, remoterocketship, himalayas-search, workable-search, weworkremotely), then LinkedIn by city
(mode=any), then LinkedIn remote searches (mode=remote). On 19 Nov Remote Rocketship gave 12 of 14 fits.
The person's title rules (SEARCH_RULES; searches.py rules --write writes the default,
templates/search-rules-example.json) apply before any text is read, to
boards and feeds too, whose postings are often sales or operations roles: another language's title form, a low
level, no level word, a word they drop, no engineering word. When one of them leaves out a title a saved search asks
for (0.103.0: the search's term with no more than a level, a work mode or a gender tag, or a term whose own words the
rule drops; a level rule aside), a line names the rule, the search, the term and the title; the rule still counts.
Example: 'title rule "no" (solution architect) leaves out 2 titles your searches ask for: search 12 "solution
architect"; ...'. A feed's posting passes only with a region of the
scope in its own location field: "Remote, Europe" passes with the region Europe, "Remote, USA only" does not. A
LinkedIn remote search's posting goes on only when its own text (from Chrome) speaks of remote work (seen: 73 of
82 were hybrid in one city; one with no saved text is named in a "no text saved" line), unless it is placed in the row's country itself, no
city ("Italy" for a row place Italy). The location check, seen 19 Nov: 32 of 40 "Europe"
postings were single-country elsewhere. A repeat of a job applied to, declined, or skipped for fit with
its requirements and the person's rules unchanged, is left out: only one proven the same offer (offers.py, 0.102.0;
before, the same employer and title, for 30 days after a fit skip). So is a title that names only main programming languages or platforms
outside the fit settings' work_languages (an other-language role, choices.py other_language), recorded skipped with
no fit check. Example: "Staff Golang Engineer" or "Senior Android Engineer" for work_languages Java.
Inside a run (0.82.0), each of these is also a problem of the run (run.py problem): a HELD line, a "no Remote
Rocketship page" line, a search read in part, "saved LinkedIn pages: 1 posting left out by its row's terms:
"Product Designer" (row 12)" (a posting saved under a row whose terms its title lacks, its place passing), and
an end by one of its own exits with a text. 0.88.0: one row a source and cause, with its count and every search id,
each with its fix: "no Remote Rocketship page: 14 pages of searches 146, 177 and 180", "read in part: 2 searches of
remoterocketship (12, 14); each stays due"; the lines printed a page or a search stay as they were.
A Remote Rocketship title with no page in two runs in a row (a 404, or the generic list) is held (searches.py
no-page, kept on its row): not fetched, not logged again, and one question on the Questions page: 'Search 146:
Remote Rocketship has no page for "principal engineer". Give other titles, or drop it?' (options "titles:I give
other titles|drop:Drop that title"; questions.py's act-on line). "titles": searches.py query <id> "<titles>";
"drop": searches.py query <id> "<the other titles>"; either takes the held title out, and searches.py release <id>
"<title>" fetches it again. Its last line: "took 742 s".
A text file saved earlier is never written over (a shorter one saved before stays).
Add --env <job-search.env> anywhere to pick the env file.
"""
import collections
import datetime
import email.utils
import hashlib
import html
import http.client
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cascade  # noqa: E402
import choices  # noqa: E402
import employerlib as el  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import offers  # noqa: E402
import reposts  # noqa: E402
import searchterms  # noqa: E402
from searchterms import TitleRule, rule_text  # noqa: E402  (0.101.0: one reader of a title rule)
from trackerlib import country_named, flat_jobs, mode_key, pay_for, pay_table, place_has, terms  # noqa: E402
from trackerlib import scope_in, search_scope  # noqa: E402  (0.118.0: the scope in force on a day)
from trackerlib import scope_of  # noqa: E402,F401  (unused here: tests/run.sh's 0.38 scope check calls it here)
from trackerlib import title_has  # noqa: E402
from trackerlib import CAPS, held_titles, link_key, shorten  # noqa: E402
from fetch_jd import MIN_TEXT, chrome_only, decoded, greenhouse_form, linkedin, postings_dir  # noqa: E402
from fetch_jd import save_form, to_text  # noqa: E402
import recordlib  # noqa: E402
import variants  # noqa: E402
import vectors  # noqa: E402
from variants import runs, usage_rows  # noqa: E402
import cli  # noqa: E402
import web  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

UA = {"User-Agent": "Mozilla/5.0 (job-search assistant)"}
# The posting texts a board's list already carries (Greenhouse with content=true, Lever, Ashby), by link: saved as
# the posting's text file when it goes to the fit check, which then reads it whole instead of fetching it (0.46.0).
TEXTS = {}
# The other places a board's posting names (Ashby's secondary locations, Lever's allLocations, Greenhouse's offices),
# by link: the place check passes the posting when one of its places passes (0.48.0; seen 23 Nov: a role open in a
# second country of the person's was left out by its first place).
PLACES_OF = {}
# 0.97.0: the links of postings a LinkedIn reader handed back with "fit": true (its text is one of the person's roles):
# the title rules and the sift's title question pass them; the place, the requirements and the fit check do not (Cenk,
# 13 Dec 2026: a good fit found by any route is prepared like any other; title rules only help find and filter).
READER_FIT = set()
GEO_PLACE = {}  # LinkedIn row id -> the place name its page of the row's own geoId showed ("Munich") (0.88.0)


def geo_place(row, place):
    """A card's place as the row's filter reads it: on a LinkedIn page of the row's own geoId, a place that names
    the page's place ("Munich, Bavaria, Germany" for a row "München") is read with the row's place before it, so the
    row's and the person's places take it; the posting keeps its own text. Example: "München, Munich, Bavaria,
    Germany"."""
    name = GEO_PLACE.get(row.get("id")) if row.get("source") == "linkedin" else None
    if not name or not row.get("place") or jsenv.plain(name) not in jsenv.plain(place):
        return place
    return f"{row['place']}, {place}"
# A Greenhouse posting's form, by link, from the job's own JSON the location check reads (0.62.0): saved beside the
# posting's text as <id>.questions.json, which the fit check copies in place of fetching the board's API.
FORMS = {}
BOARDS = ("greenhouse", "lever", "ashby", "smartrecruiters", "workable")  # each lists every open posting
API = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true",
    "lever": "https://api.lever.co/v0/postings/{board}?mode=json",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{board}",
    # Read page by page to its totalFound (SMARTRECRUITERS_PAGE a page, at most SMARTRECRUITERS_PAGES pages).
    "smartrecruiters": "https://api.smartrecruiters.com/v1/companies/{board}/postings?limit={limit}&offset={n}",
    "workable": "https://apply.workable.com/api/v1/widget/accounts/{board}",
}
# Remote job feeds: public JSON, each posting with its own location field. {term}, {geo}, {n}: filled per page.
FEED_API = {
    "remotive": "https://remotive.com/api/remote-jobs?limit=200&search={term}",
    "remoteok": "https://remoteok.com/api",
    "jobicy": "https://jobicy.com/api/v2/remote-jobs?count=100&geo={geo}&industry=dev",
    "himalayas": "https://himalayas.app/jobs/api?limit=20&offset={n}",
    "arbeitnow": "https://www.arbeitnow.com/api/job-board-api?page={n}",
    # One page per term. Remote Rocketship: board = a country slug ("italy"), a term becomes a title slug; its page
    # holds the 20 newest postings (?page= is ignored), so read it daily. Himalayas search: board = a country
    # ("Italy"); discovery only: its posting pages are blocked, so the apply link is found on the employer's site.
    # Workable search: remote postings only, no board.
    "remoterocketship": "https://www.remoterocketship.com/country/{board}/jobs/{slug}",
    "himalayas-search": "https://himalayas.app/jobs/api/search?q={term}&country={board}&sort=recent",
    "workable-search": "https://jobs.workable.com/api/v1/jobs?query={term}&workplace=remote",
    # We Work Remotely (0.48.0): an RSS feed, board = a category ("remote-back-end-programming-jobs"); no board: the
    # whole feed. Its region is the posting's place; its description is the text.
    "weworkremotely": "https://weworkremotely.com/categories/{board}.rss",
}
# A board's EU host (a row's region=eu: searches.py board_of keeps it from jobs.eu.lever.co or
# job-boards.eu.greenhouse.io); fetch_jd.py reads the same two.
API_EU = {"greenhouse": "https://boards-api.eu.greenhouse.io/v1/boards/{board}/jobs?content=true",
          "lever": "https://api.eu.lever.co/v0/postings/{board}?mode=json"}
SMARTRECRUITERS_PAGE, SMARTRECRUITERS_PAGES = 100, 20
FEEDS = tuple(FEED_API)
WWR_ALL = "https://weworkremotely.com/remote-jobs.rss"
# Jobicy by tag (0.48.0): a row's tag=<tags> reads one page per region and tag instead of the dev industry's page.
JOBICY_TAG = "https://jobicy.com/api/v2/remote-jobs?count=100&geo={geo}&tag={tag}"
# Himalayas search pages per term, newest first, read while a page holds postings from the window's start on (0.48.0;
# seen 23 Nov: 1 page a term found 9 high fits in a week, 3 pages 19).
HIMALAYAS_PAGES = 3
# The sources a row's terms are a search at, not a title filter: LinkedIn's keywords, a Himalayas or Remotive or
# Workable search, a Remote Rocketship title page, Jobicy's tags. With title rules that name an engineering word
# (need), those rules filter such a row's titles (wanted).
SEARCHING = ("linkedin", "himalayas-search", "remotive", "workable-search", "remoterocketship")
DISCOVERY_ONLY = ("himalayas", "himalayas-search")  # the apply link is the employer's own careers page
# Every source but LinkedIn: 3 s between calls of one source; 2 refusals (429) in a row stop it for the run, its
# searches stay due (19 Nov: Himalayas and Workable refused every call after ~100 at 1.2 s).
SOURCE_GAP, SOURCE_REFUSALS = 3.0, 2
# A 429 is tried once more after this many seconds, before it counts as a refusal (0.52.0; seen 24 Nov: two feeds
# answered 429 once and their rows stayed due for a run).
RETRY_WAIT = 20
# A posting open to more than one country, or to a region: the Workable search keeps it (with remote work).
WIDE = re.compile(r"(?i)\b(EU|EMEA|Europe|European Union|worldwide|anywhere)\b")
# A place that says remote with a word of degree before it: read as plain "remote" (0.46.6). Example: "Full Remote".
FULL_REMOTE = re.compile(r"(?i)(?:\b(?:full|fully|completely|entirely)|\b100\s*%)[\s-]+remote\b")
# Hiring only in another country (18 Nov gate): the person's places decide whether it is "another" one. Each takes a
# list of places (0.48.0; seen 23 Nov: "Locations : Remote - India / Europe" read as India alone left out a high fit):
# "India / Europe", "Germany or Austria"; places_in splits it. A comma never joins two places here, it runs one on:
# "Turin, Italy" is one place (30 Nov 2026: "Remote - Turin, Italy" was read as Turin alone and left out).
# A found word counts only when it is a place the check can name (nameable): "Remote-First", "Remote, Full-Time",
# "Remote - Acme GmbH" or "located in CET" say nothing, and the fit check reads the posting.
_ONLY_WORD, _REMOTE_WORD = r"[A-Z][A-Za-z.]+(?: [A-Z][A-Za-z.]+)*", r"[A-Z][A-Za-z]+(?: [A-Z][a-z]+)?"
_ONLY_PLACE, _REMOTE_PLACE = rf"{_ONLY_WORD}(?:, {_ONLY_WORD})*", rf"{_REMOTE_WORD}(?:, {_REMOTE_WORD})*"
_AND = r"[ \t]*(?:/|&|\bor\b|\band\b)[ \t]*"
ONLY_IN = re.compile(r"\b(?i:must|need to|needs to|required to|should|have to)\s+(?i:be\s+)?(?i:based|located|"
                     r"reside|residing|resident|live|living)\s+(?i:in)\s+(?:the\s+)?"
                     rf"({_ONLY_PLACE}(?:{_AND}{_ONLY_PLACE})*)")
REMOTE_IN = re.compile(rf"\b(?i:remote)\s*[-–(,]\s*({_REMOTE_PLACE}(?:{_AND}{_REMOTE_PLACE})*)")
# "US" and "U.S." in capitals only: "saves us hours" is no US hours (30 Nov 2026); the other zone names in any case.
# Between the zone and its word only spaces: "CONTACT US<line break>Hours of work" is none.
TIME_ZONES = re.compile(r"\b(?:US|U\.S\.|(?i:North American?|EST|PST|CST|Pacific|Eastern|Central))[ \t]+"
                        r"(?i:time\s*zones?|hours|business hours)\b")
# Another region joined to the US zone ("European and US time zones", "EU/US hours"), or a non-US zone near it
# ("you will mostly work CET"): no US working hours (text_out).
ZONE_JOINED = re.compile(r"(?i)\b(?:europe(?:an)?|eu|emea|uk|british|apac|asia(?:n)?|latam|african?|cet|cest|eet|"
                         r"eest|wet|gmt|bst)\s*(?:,|/|&|\band\b|\bor\b|\bplus\b)\s*(?:the\s+)?$")
# Never a zone right after a clock time: "EST hours (15:00-23:00 CET)" only converts them.
OTHER_ZONE = re.compile(r"(?<!\d)(?<!\d\s)(?<![apAP][mM])(?<![apAP][mM]\s)\b(?:CET|CEST|EET|EEST|WET|GMT|BST)\b")
# The places the location check can name besides the person's own (PLACES, NOT_PLACES, the remote regions): every
# country, the world's regions and the US states, lowercase; ABBREVIATIONS in capitals only ("Join Us" names none).
COUNTRIES = (
    "afghanistan, albania, algeria, andorra, angola, antigua and barbuda, argentina, armenia, australia, austria, "
    "azerbaijan, bahamas, bahrain, bangladesh, barbados, belarus, belgium, belize, benin, bhutan, bolivia, bosnia, "
    "bosnia and herzegovina, botswana, brazil, brunei, bulgaria, burkina faso, burundi, cabo verde, cape verde, "
    "cambodia, cameroon, canada, central african republic, chad, chile, china, colombia, comoros, congo, costa rica, "
    "croatia, cuba, cyprus, czechia, czech republic, denmark, djibouti, dominica, dominican republic, ecuador, egypt, "
    "el salvador, equatorial guinea, eritrea, estonia, eswatini, ethiopia, fiji, finland, france, gabon, gambia, "
    "georgia, germany, ghana, greece, grenada, guatemala, guinea, guinea-bissau, guyana, haiti, honduras, hong kong, "
    "hungary, iceland, india, indonesia, iran, iraq, ireland, israel, italy, ivory coast, jamaica, japan, jordan, "
    "kazakhstan, kenya, kiribati, kosovo, kuwait, kyrgyzstan, laos, latvia, lebanon, lesotho, liberia, libya, "
    "liechtenstein, lithuania, luxembourg, macau, madagascar, malawi, malaysia, maldives, mali, malta, "
    "marshall islands, mauritania, mauritius, mexico, micronesia, moldova, monaco, mongolia, montenegro, morocco, "
    "mozambique, myanmar, namibia, nauru, nepal, netherlands, the netherlands, holland, new zealand, nicaragua, niger, "
    "nigeria, north korea, north macedonia, macedonia, norway, oman, pakistan, palau, palestine, panama, "
    "papua new guinea, paraguay, peru, philippines, poland, portugal, puerto rico, qatar, romania, russia, rwanda, "
    "saint lucia, samoa, san marino, saudi arabia, senegal, serbia, seychelles, sierra leone, singapore, slovakia, "
    "slovenia, solomon islands, somalia, south africa, south korea, korea, south sudan, spain, sri lanka, sudan, "
    "suriname, sweden, switzerland, syria, taiwan, tajikistan, tanzania, thailand, timor-leste, togo, tonga, "
    "trinidad and tobago, tunisia, turkey, turkiye, turkmenistan, tuvalu, uganda, ukraine, united arab emirates, "
    "united kingdom, great britain, britain, england, scotland, wales, northern ireland, united states, "
    "united states of america, america, uruguay, uzbekistan, vanuatu, vatican, venezuela, vietnam, yemen, zambia, "
    "zimbabwe")
WORLD_REGIONS = (
    "europe, european union, european economic area, eea, emea, americas, north america, south america, "
    "latin america, central america, caribbean, asia, asia pacific, southeast asia, east asia, middle east, africa, "
    "oceania, nordics, nordic countries, scandinavia, baltics, balkans, benelux, iberia, central europe, "
    "eastern europe, western europe, northern europe, southern europe, worldwide, anywhere, global")
US_STATES = (
    "alabama, alaska, arizona, arkansas, california, colorado, connecticut, delaware, florida, hawaii, idaho, "
    "illinois, indiana, iowa, kansas, kentucky, louisiana, maine, maryland, massachusetts, michigan, minnesota, "
    "mississippi, missouri, montana, nebraska, nevada, new hampshire, new jersey, new mexico, new york, "
    "north carolina, north dakota, ohio, oklahoma, oregon, pennsylvania, rhode island, south carolina, south dakota, "
    "tennessee, texas, utah, vermont, virginia, washington, west virginia, wisconsin, wyoming")
NAMED_PLACES = {w.strip() for w in ", ".join((COUNTRIES, WORLD_REGIONS, US_STATES)).split(",") if w.strip()}
EVERYWHERE = ("worldwide", "anywhere", "global")  # a match that names one of these is never outside the person's places
ABBREVIATIONS = re.compile(r"\b(?:US|USA|U\.S\.|UK|EU|EEA|EMEA|APAC|LATAM|UAE|DACH|CEE|MENA|ANZ)(?![A-Za-z])")
LOCATION_CHECKS = 60  # postings whose own page is read for the location check, per run (LOCATION_CHECKS)
# A remote LinkedIn search returns city hybrid jobs too (18 Nov: 73 of 82): its posting goes to the funnel only when
# its own text speaks of remote work.
REMOTE_WORDS = re.compile(r"(?i)\b(remote|remotely|fully[- ]remote|da remoto|in remoto|full remote|telelavoro|"
                          r"uzaktan|work from home|work from anywhere|distributed team)\b")


def get(url):
    """A page's text. A cut answer or a bad link (http.client: IncompleteRead, InvalidURL, BadStatusLine) is no
    OSError of its own: raised as one, so every caller's "not read" holds it."""
    try:
        with web.urlopen(urllib.request.Request(url, headers=UA), 30) as r:  # http and https only (0.109.0)
            return decoded(r)  # its declared charset, else UTF-8 (fetch_jd.decoded)
    except http.client.HTTPException as problem:
        raise OSError(f"{type(problem).__name__} {problem}"[:200]) from problem


def day(value):
    """A date as YYYY-MM-DD from an ISO text or epoch milliseconds; "" when unknown or out of range."""
    if isinstance(value, (int, float)):
        seconds = value if value < 1e11 else value / 1000  # feeds give seconds, boards milliseconds
        try:
            return datetime.datetime.fromtimestamp(seconds, datetime.timezone.utc).date().isoformat()
        except (OverflowError, OSError, ValueError):  # out of range (negative on Windows, 1e20): unknown, as cascade's
            return ""
    m = re.match(r"\d{4}-\d{2}-\d{2}", str(value or ""))
    return m.group(0) if m else ""


class Refused(Exception):
    """An HTTP error from a source: its code (404 for a board that is gone, 429 for a source refusing)."""

    def __init__(self, code):
        super().__init__(f"HTTP {code}")
        self.code = code


# A card's first line on LinkedIn's signed-in search page (30 Nov 2026): "Selected, " before the title of the card
# that is open, " (Verified job)" after a verified posting's.
CARD_TITLE = re.compile(r"(?:Selected,\s+)?(.*?)(?:\s+\(Verified job\))?")


def card_title(title):
    """A LinkedIn card's title without the page's own words. Example: "Selected, Backend Engineer (Verified job)" ->
    "Backend Engineer"; "Backend Engineer" stays."""
    return CARD_TITLE.fullmatch(" ".join(str(title or "").split())).group(1)


def same_place(row_place, shown):
    """True when the place a saved LinkedIn page showed is the row's (0.88.0): its first part (the city, or a country
    alone) is one of the row's place terms, case and accents aside; a row with no place takes any. Example: row
    "Rome" and "Rome, Lazio, Italy" -> True; row "Italy" and "Milan, Lombardy, Italy" -> False."""
    wanted = [country_named(t) for t in terms(row_place)]
    return not wanted or country_named(str(shown or "").split(",")[0]).strip() in wanted


def parse(source, board, text):
    """[(title, company, place, date, url)] from one source's answer."""
    if source == "linkedin":
        # A page saved from Chrome (0.50.3): its postings, each with its text read in Chrome. A link is kept as
        # /jobs/view/<number>/, whatever tracking the page added; a card of the signed-in search page (0.88.0) has no
        # link, its id (componentkey "job-card-component-ref-<id>") makes it.
        out = []
        for j in json.loads(text).get("postings", []):
            url = str(j.get("url") or "")
            card = str(j.get("id") or "").strip()
            # The last number of the path, as searches.py key_of reads it: a slug's title may hold another one
            # ("software-engineer-r-123456-at-acme-4012345678").
            m = re.search(r"currentJobId=(\d{6,})", url)
            view = urllib.parse.urlparse(url).path.partition("/view/")[2].split("/")[0]
            found = [card] if re.fullmatch(r"[0-9]{6,}", card) else [m.group(1)] if m else re.findall(r"\d{6,}", view)
            url = f"https://www.linkedin.com/jobs/view/{found[-1]}/" if found else url.split("?")[0]
            keep_text(url, str(j.get("text") or ""))
            if j.get("fit") is True and url in TEXTS:  # a fit read in a text, never a card alone
                READER_FIT.add(url)
            out.append((card_title(j.get("title")), str(j.get("company") or "").strip(),
                        str(j.get("place") or "").strip(), day(j.get("date")), url))
        return out
    data = next_data(text) if source == "remoterocketship" else text if source == "weworkremotely" else json.loads(text)
    if source in FEEDS:
        return feed_postings(source, data, board)
    name = board
    if source == "greenhouse":
        for j in data.get("jobs", []):
            keep_numbers(source, j.get("absolute_url"), j)
            keep_text(j.get("absolute_url", ""), html.unescape(j.get("content") or ""))
            # An office's location, never its name: a name groups offices ("EMEA", "Remote").
            keep_places(j.get("absolute_url", ""), [o.get("location") for o in j.get("offices") or []
                                                    if isinstance(o, dict)],
                        (j.get("location") or {}).get("name", ""))
        return [(j.get("title", ""), name, (j.get("location") or {}).get("name", ""),
                 day(j.get("first_published") or j.get("updated_at")), j.get("absolute_url", "")) for j in data.get("jobs", [])]
    if source == "lever":
        for j in data:
            lists = "".join(f"<h3>{x.get('text')}</h3><ul>{x.get('content') or ''}</ul>" for x in j.get("lists") or [])
            keep_text(j.get("hostedUrl", ""), (j.get("description") or "") + lists + (j.get("additional") or ""))
            keep_numbers(source, j.get("hostedUrl"), j)
            cat, remote = j.get("categories") or {}, str(j.get("workplaceType", "")).lower() == "remote"
            keep_places(j.get("hostedUrl", ""), [remote_flagged(x, remote) for x in cat.get("allLocations") or [] if x],
                        remote_flagged(cat.get("location", ""), remote))
        return [(j.get("text", ""), name, remote_flagged((j.get("categories") or {}).get("location", ""),
                                                         str(j.get("workplaceType", "")).lower() == "remote"),
                 day(j.get("createdAt")), j.get("hostedUrl", "")) for j in data]
    if source == "ashby":
        listed = [j for j in data.get("jobs", []) if j.get("isListed", True)]
        for j in listed:
            keep_numbers(source, j.get("jobUrl"), j)
            keep_text(j.get("jobUrl", ""), j.get("descriptionHtml") or j.get("descriptionPlain") or "")
            remote = bool(j.get("isRemote")) or str(j.get("workplaceType", "")).lower() == "remote"
            keep_places(j.get("jobUrl", ""), [remote_flagged(x.get("location", ""), remote)
                                              for x in j.get("secondaryLocations") or [] if isinstance(x, dict)],
                        remote_flagged(j.get("location", ""), remote))
        return [(j.get("title", ""), name, remote_flagged(j.get("location", ""), bool(j.get("isRemote"))
                                                          or str(j.get("workplaceType", "")).lower() == "remote"),
                 day(j.get("publishedAt")), j.get("jobUrl", "")) for j in listed]
    if source == "smartrecruiters":
        for j in data.get("content", []):
            keep_numbers(source, f"https://jobs.smartrecruiters.com/{board}/{j.get('id', '')}", j)
        return [(j.get("name", ""), (j.get("company") or {}).get("name", name),
                 remote_flagged(", ".join(x for x in ((j.get("location") or {}).get("city"),
                                                     (j.get("location") or {}).get("country")) if x),
                                bool((j.get("location") or {}).get("remote"))),
                 day(j.get("releasedDate")), f"https://jobs.smartrecruiters.com/{board}/{j.get('id', '')}")
                for j in data.get("content", [])]
    if source == "workable":
        return [(j.get("title", ""), data.get("name") or name,
                 remote_flagged(", ".join(x for x in (j.get("city"), j.get("country")) if x),
                                bool(j.get("telecommuting"))),
                 day(j.get("published_on")), j.get("url") or j.get("shortlink", "")) for j in data.get("jobs", [])]
    return []


def remote_flagged(place, remote):
    """A board's own remote flag, in the place's words, so the place check treats the posting as remote (0.46.0;
    before, a remote job filed under a city outside the person's places was dropped). Example: "Remote - Berlin,
    Germany"."""
    if not remote or "remote" in jsenv.plain(place or ""):
        return place or ("Remote" if remote else "")
    return f"Remote - {place}" if place else "Remote"


def keep_numbers(source, url, job):
    """What a board's answer says of a posting beside its link, by link (NUMBERS, 0.102.0): its job numbers and team
    (offers.board_numbers), for the offer check."""
    if url:
        NUMBERS[url] = offers.board_numbers(source, job)


def keep_text(url, markup):
    """A source's own posting text, kept by link for the fit check (TEXTS); shorter than fetch_jd.py's MIN_TEXT it
    is no posting (a title, a summary)."""
    text = to_text(markup if isinstance(markup, str) else "")
    if url and len(text) >= MIN_TEXT:
        TEXTS[url] = text


def keep_texts(jobs, field, link):
    """keep_text for each posting of a feed's answer whose field holds its whole text (0.82.0; seen 30 Nov: 11 of 17
    postings graded unread came from Himalayas, whose answer held their description). A summary (Himalayas' excerpt,
    Jobicy's jobExcerpt) is never kept as the text."""
    for j in jobs if isinstance(jobs, list) else []:
        if isinstance(j, dict):
            keep_text(str(link(j) or ""), j.get(field))


def keep_ends(jobs, field, link):
    """Each posting's end date from its source's own field (ENDS, by link; 0.89.0). Example: Himalayas' expiryDate,
    a Unix time."""
    for j in jobs if isinstance(jobs, list) else []:
        if isinstance(j, dict) and link(j) and cascade.ends_value(j.get(field)):
            ENDS[str(link(j))] = cascade.ends_value(j.get(field))


def keep_places(url, places, primary):
    """A board's posting's other places, by link (PLACES_OF): each once, the first place left out. A posting that is
    not remote keeps only concrete ones: a bare "Remote" or a region alone ("EMEA") would pass an office job anywhere.
    Example: an Ashby posting in "Berlin, Germany" with the secondary location "Remote - Italy"."""
    primary = str(primary or "").strip()
    remote = remote_like(jsenv.plain(primary))
    other = [p for p in dict.fromkeys(str(x).strip() for x in places if x)
             if p and p != primary and (remote or not remote_like(jsenv.plain(p)))]
    if url and other:
        PLACES_OF[url] = other


def next_data(text):
    """A Remote Rocketship page's postings: {"jobs": props.pageProps.initialJobOpenings} of its __NEXT_DATA__, and
    "generic": True when the page is the country's list of every remote job, not a title's (rocketship_title_page)."""
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', text, re.S)
    if not m:
        raise ValueError("no __NEXT_DATA__ on the page")
    data = json.loads(m.group(1))
    props = (data.get("props") or {}).get("pageProps") or {}
    return {"jobs": props.get("initialJobOpenings") or [], "generic": not rocketship_title_page(data),
            "weekly": props.get("initialWeeklyNewCount")}


def rocketship_title_page(data):
    """False when a Remote Rocketship page is the generic list a title it does not know falls back to: its
    __NEXT_DATA__ query names no title (jobsInput). Seen 21 Nov: germany/jobs/tech-lead and germany/jobs/xyz gave the
    same 20 newest remote jobs of any title, query {}; germany/jobs/engineering-manager gave query {"jobsInput":
    "entwicklungsleiter"}. A page without a query (an older saved answer) counts as a title page."""
    return "query" not in data or bool((data.get("query") or {}).get("jobsInput"))


LANGUAGES = None  # the words of the person's languages: the profile's, then the master record's (read once)
LANGUAGE_LEFT = {}  # a required language the records do not list -> the postings it left out this run
# A language's own name, accents dropped, read as its English one, so the record may spell it either way.
NATIVE_NAMES = {"deutsch": "german", "turkce": "turkish", "espanol": "spanish", "castellano": "spanish",
                "francais": "french", "italiano": "italian", "portugues": "portuguese", "nederlands": "dutch",
                "polski": "polish", "svenska": "swedish", "norsk": "norwegian", "dansk": "danish", "suomi": "finnish",
                "cestina": "czech", "magyar": "hungarian", "romana": "romanian"}
# An entry that is a language's code alone (ISO 639-1, a region after it allowed: "en", "en-US"), read as its English
# name (0.88.0; seen 2 Dec: Remote Rocketship's "en" left out every posting for a person who lists English).
CODES = {"en": "english", "de": "german", "tr": "turkish", "es": "spanish", "fr": "french", "it": "italian",
         "pt": "portuguese", "nl": "dutch", "pl": "polish", "sv": "swedish", "no": "norwegian", "nb": "norwegian",
         "da": "danish", "fi": "finnish", "cs": "czech", "hu": "hungarian", "ro": "romanian"}


def language_words(text):
    """A language entry's words in ASCII and lowercase, a native name read as its English one, an entry that is a
    code alone as its name. Example: "Deutsch (C1)" -> {"german", "c"}; "en-US" -> {"english"}."""
    plain = jsenv.plain(text)  # 0.104.0: the dotless i was dropped, not read as an i
    code = re.fullmatch(r"\s*([a-z]{2})(?:[-_][a-z]{2})?\s*", plain)
    if code and code.group(1) in CODES:
        return {CODES[code.group(1)]}
    return {NATIVE_NAMES.get(w, w) for w in re.findall(r"[a-z]+", plain)}


def known_languages():
    """The words of the person's languages (strings, or {"language": ...}): the profile's person.languages first,
    then the master record's languages, in both of its shapes (0.65.0); empty when neither lists one."""
    global LANGUAGES
    if LANGUAGES is None:
        import careerlib
        import profilelib
        LANGUAGES = set()
        env = globals().get("ENV")  # set by main(); a test may call this without it
        path = env.path("MASTER_RECORD") if env is not None and env.get("MASTER_RECORD") else ""
        try:
            profile = profilelib.load(env) if env is not None else {}
            problem = "error" if profile.get("error") else ""  # cenk-base's error text may hold a value: not shown
        except (Exception, SystemExit) as fault:  # noqa: BLE001 (a profile that cannot be read leaves the record's)
            profile, problem = {}, type(fault).__name__
        if problem:  # said once: LANGUAGES is read once a run
            progress(f"the profile's languages are not read ({problem}): the master record's alone")
        own = (profile.get("data") or {}).get("person") if not problem else None
        items = own.get("languages") if isinstance(own, dict) and isinstance(own.get("languages"), list) else []
        try:
            with open(path, encoding="utf-8-sig") as fh:
                record = json.load(fh) or {}
        except (OSError, ValueError, AttributeError):
            record = {}
        if isinstance(record, dict):
            # The same key in both shapes; a record newer than the plugin ends the script (careerlib: every reader).
            careerlib.schema_of(record)
            items = items + (record.get("languages") if isinstance(record.get("languages"), list) else [])
        for item in items:
            name = item.get("language") or item.get("name") if isinstance(item, dict) else item
            if name:
                LANGUAGES |= language_words(name)
    return LANGUAGES


def language_ok(job):
    """False when a Remote Rocketship posting requires a language the records do not list at all, so it never costs a
    fit check (0.46.6; seen 21 Nov: 9 hard skips for a language). A language matches by any word of its name, in its
    own spelling too ("Deutsch" is German), or by its code ("en" is English, 0.88.0). With no languages recorded,
    every posting passes."""
    need = [str(x).strip() for x in job.get("requiredLanguages") or [] if str(x).strip()]
    known = known_languages() if need else set()
    missing = [x for x in need if known and not language_words(x) & known]
    for x in missing:
        LANGUAGE_LEFT[x] = LANGUAGE_LEFT.get(x, 0) + 1
    return not missing


def language_left(postings, fit):
    """{posting id: why} for the postings whose title alone makes an other-language role (0.46.8,
    choices.other_language): a skip with no fit check, in the fit check's own words. None without work_languages.
    Example: "Staff Golang Engineer" for work_languages ["Java"] -> "fit: a hard gap: other-language role (title:
    Go): no work use in the record"."""
    out = {}
    for p in postings:
        other = choices.other_language({"title": p["title"]}, fit)
        if other:
            out[p["id"]] = "fit: a hard gap: " + other
    return out


# A language an ad's text asks for (0.107.0, evaluate.py ungraded's sample): its name (a German compound such as
# "Deutschkenntnisse" too) with a level (ASK_STRONG) in its sentence, or a word that makes it needed (ASK_NEED) in its
# own part of it (a comma parts it), and no word in that part that makes it a plus; each within ASK_NEAR characters.
# "polish" (a verb too) and "romana" (Italian for "Roman" too) count only with a level in their own part. Example:
# "Fluent in English, German and French" asks all three; "Fluent German required, English is a plus" asks German;
# "German is a plus", "Spanish team; fluent English" (Spanish), "React Native or Flutter; English" and "sede romana,
# inglese indispensabile" ask none.
ASK_NEAR = 40
ASK_NAMES = "|".join(sorted(set(CODES.values()) | set(NATIVE_NAMES), key=len, reverse=True))
LANGUAGE_NAME = re.compile(rf"\b({ASK_NAMES})(?:kenntniss\w*)?\b")
AMBIGUOUS = ("polish", "romana")
ASK_SENTENCE, ASK_PART = re.compile(r"[.;:|\n]"), re.compile(r"[.;:|\n,]")
ASK_STRONG = re.compile(r"\b(?:[abc][12]|fluent\w*|fluency|mother tongue|madrelingua|proficien\w*|verhandlungssicher|"
                        r"fliessend|courant|fluente)\b"  # "native" only as a language's: never "cloud native"
                        rf"|\bnative(?:[- ](?:speaker|level|language|proficiency)\b|\s*\)|\s+(?:{ASK_NAMES})\b)")
ASK_NEED = re.compile(r"\b(?:business[- ]level|required|mandatory|must|essential|excellent|very good|sehr gut\w*|"
                      r"obligatoire|indispensab\w*|imprescindibile)\b")
ASK_PLUS = re.compile(r"\b(?:plus|nice[- ]to[- ]have|advantage\w*|bonus|preferred|desirable|ideally|beneficial|asset|"
                      r"welcome|von vorteil|wunschenswert|un atout|gradit\w*)\b")


def cut_around(flat, m, cut):
    """The text around a match, ASK_NEAR characters a side at most, ended each side at the first cut. Example: in
    "rome office; fluent german, english a plus" around "german" with ASK_PART -> " fluent german"."""
    lo, hi = max(0, m.start() - ASK_NEAR), m.end() + ASK_NEAR
    cuts = [c.end() for c in cut.finditer(flat, lo, m.start())]
    stop = cut.search(flat, m.end(), hi)
    return flat[cuts[-1] if cuts else lo:stop.start() if stop else hi]


def asked_languages(text):
    """The languages an ad's text asks for, by their English names (language_words). Example: "Sehr gute
    Deutschkenntnisse" -> {"german"}; "Fluent English; Spanish is a plus" -> {"english"}; "Native German speaker"
    -> {"german"}."""
    flat = jsenv.plain(text or "")
    out = set()
    for m in LANGUAGE_NAME.finditer(flat):
        name, part = m.group(1), cut_around(flat, m, ASK_PART)
        if ASK_PLUS.search(part):
            continue
        if ASK_STRONG.search(part if name in AMBIGUOUS else cut_around(flat, m, ASK_SENTENCE)) \
                or (name not in AMBIGUOUS and ASK_NEED.search(part)):
            out |= language_words(name)
    return out


# The language an ad is mostly written in (0.108.0, evaluate.py ungraded's sample; seen 18 Dec: an ad in Spanish
# names no language it asks). AD_WORDS: each language's frequent short words, accents dropped (jsenv.plain); a word
# in two lists counts for neither (AD_WORD). A sentence is in the language with the most of its words, a tie in none;
# the ad is in one when the sentences in it hold AD_MIN_WORDS words or more and AD_SHARE of the words of all sentences
# in a language. Norwegian and Danish share most short words: an ad in either is seldom named. Hand-written: the
# scripts need no install, and each detector found (lingua, ELD, langdetect, py3langid) needs one. Example: a Spanish
# ad of 90 words -> "spanish"; an English ad with one German line -> "english"; two thirds Spanish, one third English
# -> none.
AD_WORDS = {
    "english": "the of and to in is you that it for on with as are be this your we have or at by from will our an "
               "can all who what about their they do no per",
    "german": "und der die das in zu den von mit ist fur auf im dem nicht ein eine einen sich auch es an als wir sie "
              "du dich dir dein deine bei oder werden wird sind uber unser unsere ihre ihr",
    "spanish": "de la que el en y a te los se del las un por con no una su para es al lo como mas pero sus le ya o "
               "este esta nuestro nuestra nuestros tambien muy donde cuando buscamos ofrecemos trabajo equipo",
    "french": "de la le et les des en du un une est que pour dans qui pas par sur au aux avec ce cette nous vous "
              "votre notre nos vos sont etre il plus",
    "italian": "di e il la che in a per un una del della delle dei degli gli nel nella con non si da al lo le sono "
               "alla anche piu nostro nostra essere ed questo questa su",
    "portuguese": "de a o que e do da em um para com nao uma os no se na por mais as dos das como mas ao ele sua seu "
                  "nos ser voce nosso nossa sao muito tambem",
    "dutch": "de en van het een in is dat op te met voor zijn die niet aan er je als bij ook of naar wij we ons onze "
             "jouw jij hebben wordt worden",
    "polish": "i w z na sie do nie to jest a o ze dla jak po od przez czy lub sa oraz nasz nasza naszego naszej "
              "ktory ktora ktore byc takze bedzie jako ale oferujemy wymagania doswiadczenie pracy zespole",
    "swedish": "och i att det som en pa ar av for med till den har inte om ett vi du kan sig vara eller hos din dig "
               "oss vill",
    "norwegian": "og i er det som en pa for av med til den har ikke om et vi du kan seg vare eller hos din deg oss "
                 "vil skal",
    "danish": "og i er det som en at pa for af med til den har ikke om et vi du kan sig vare eller hos din dig os "
              "vil skal",
    "finnish": "ja on ei etta se olla tai kanssa sinun meidan myos kuin joka jossa ole voi tama hyvin",
    "czech": "a v se na je z ze do to s k o pro jsou jsme nebo take pri ktery ktera ktere byt jako ale bude",
    "hungarian": "a az es hogy nem egy van is meg de ha csak mint vagy ez azt ami aki kell lesz mar szamara "
                 "valamint vagyunk",
    "romanian": "si in de la cu pe a o un este care pentru nu sa din ce mai sunt fi al ale sau ca prin noastra "
                "nostru",
    "turkish": "ve az bir bu ile icin olarak da de olan en cok gibi daha veya ya ise sahip olmak ilgili uzere kadar "
               "sonra",
}
AD_SEEN = collections.Counter(w for words in AD_WORDS.values() for w in set(words.split()))
AD_WORD = {w: name for name, words in AD_WORDS.items() for w in words.split() if AD_SEEN[w] == 1}
AD_MIN_WORDS, AD_SHARE = 40, 0.75
AD_SENTENCE = re.compile(r"[.!?;:\n]")


def ad_language(text):
    """The language an ad's text is mostly written in, by its English name (language_words), or "" for a short or a
    mixed text. Example: a Spanish ad -> "spanish"; an English ad with one German line -> "english"."""
    words = collections.Counter()
    for part in AD_SENTENCE.split(jsenv.plain(text or "")):
        tokens = re.findall(r"[a-z]+", part)
        top = collections.Counter(AD_WORD[w] for w in tokens if w in AD_WORD).most_common(2)
        if top and (len(top) == 1 or top[0][1] > top[1][1]):
            words[top[0][0]] += len(tokens)
    name, count = (words.most_common(1) or [("", 0)])[0]
    return name if count >= AD_MIN_WORDS and count >= AD_SHARE * sum(words.values()) else ""


def language_asked_out(text):
    """Why an ad's text asks a language the records do not list (known_languages), or "": a hard gap the fit check
    stops on. The language the ad is mostly written in is asked too (ad_language, 0.108.0). With no language
    recorded, "" (language_ok's rule). Example: "Fluent German (C1)" for a record of English and Italian -> "a
    required language the records do not list: german"; an ad in Spanish -> "...: spanish"."""
    asked = asked_languages(text) | ({ad_language(text)} - {""})
    known = known_languages() if asked else set()
    missing = sorted(x for x in asked if known and x not in known)
    return "a required language the records do not list: " + ", ".join(missing) if missing else ""


def feed_postings(source, data, board=""):
    """[(title, company, place, date, url)] from a remote feed's answer; the place reads "Remote, <its region>". A
    posting that names no region never reads as a bare "Remote" (which passes anywhere): often it is US-only."""
    remote = lambda where: "Remote, " + (str(where or "").strip() or "no region given")  # noqa: E731 (null: none)
    # The source's list of postings: "jobs" (or "data" for Arbeitnow, the answer itself for RemoteOK). A list that is
    # null or no list is ValueError: the caller's "not read (...); it stays due" (an outage answers no postings); an
    # item that is no object is passed over (0.82.0; before, the row was "not read" by its TypeError).
    jobs = []
    if source != "weworkremotely":
        found = data if isinstance(data, list) else (data.get("data" if source == "arbeitnow" else "jobs")
                                                     if isinstance(data, dict) else None)
        if not isinstance(found, list):
            raise ValueError(f"{source}: its list of postings is {type(found).__name__}")
        jobs = [j for j in found if isinstance(j, dict)]
    if source == "remoterocketship":
        country = board.replace("-", " ").title()
        out = []
        for j in jobs:
            if j.get("dateDeleted"):
                continue
            low = j.get("isEntryLevel") or j.get("isJunior")
            left_out = "its level: entry or junior" if low else "" if language_ok(j) else \
                "a required language the records do not list"
            # The posting's own countries, else the board's (0.46.6; seen 21 Nov: a posting open only in Poland read
            # "Remote, Europe" from the europe board, and 36 such hard skips cost a fit check each in one catch-up).
            own = ", ".join(str(c) for c in j.get("locationCountries") or [] if c) or str(j.get("location") or "")
            where = own or country
            kind = j.get("locationType", "remote")
            posting = (j.get("roleTitle", ""),
                       ((j.get("company") or {}) if isinstance(j.get("company"), dict) else {}).get("name", ""),
                       remote(where) if kind == "remote" else f"{kind}, {where}",
                       day(j.get("created_at")), j.get("url", ""))
            if left_out:
                BOARD_LEFT.append((posting, left_out))
            else:
                out.append(posting)
        return out
    if source == "himalayas-search":
        keep_texts(jobs, "description", lambda j: j.get("applicationLink") or j.get("guid"))
        keep_ends(jobs, "expiryDate", lambda j: j.get("applicationLink") or j.get("guid"))
        return [(j.get("title", ""), j.get("companyName", ""),
                 remote(", ".join(j.get("locationRestrictions") or []) or "Worldwide"), day(j.get("pubDate")),
                 j.get("applicationLink") or j.get("guid") or "") for j in jobs]
    if source == "workable-search":
        keep_texts(jobs, "description", lambda j: j.get("url"))
        out = []
        for j in jobs:
            if j.get("workplace") != "remote":
                continue
            places = [x for x in (j.get("locations") or []) if x and x != "TELECOMMUTE"]
            where = ", ".join(places[:4]) or (j.get("location") or {}).get("countryName") or ""
            wide = dict.fromkeys(m.group(1) for m in WIDE.finditer(" ".join(str(j.get(k) or "")
                                                                            for k in ("title", "description"))))
            out.append((j.get("title", ""), (j.get("company") or {}).get("title", ""),
                        remote(", ".join([where] * bool(where) + list(wide))), day(j.get("created")), j.get("url", "")))
        return out
    if source == "remotive":
        # Its answer holds the posting's text in description (HTML, in jobs), seen 1 Dec 2026.
        keep_texts(jobs, "description", lambda j: j.get("url"))
        return [(j.get("title", ""), j.get("company_name", ""), remote(j.get("candidate_required_location", "")),
                 day(j.get("publication_date")), j.get("url", "")) for j in jobs]
    if source == "remoteok":
        # Its answer holds the posting's text in description (HTML; element 0 is a legal notice), seen 1 Dec 2026.
        keep_texts(jobs, "description", lambda j: j.get("url"))
        return [(j.get("position", ""), j.get("company", ""), remote(j.get("location", "")), day(j.get("date")),
                 j.get("url", "")) for j in jobs if j.get("position")]
    if source == "jobicy":
        # Its answer holds the posting's text in jobDescription (HTML), seen 1 Dec 2026; jobExcerpt is a summary.
        keep_texts(jobs, "jobDescription", lambda j: j.get("url"))
        return [(j.get("jobTitle", ""), j.get("companyName", ""), remote(j.get("jobGeo", "")), day(j.get("pubDate")),
                 j.get("url", "")) for j in jobs]
    if source == "himalayas":
        keep_texts(jobs, "description", lambda j: j.get("applicationLink") or j.get("guid"))
        keep_ends(jobs, "expiryDate", lambda j: j.get("applicationLink") or j.get("guid"))
        return [(j.get("title", ""), j.get("companyName", ""),
                 remote(", ".join(j.get("locationRestrictions") or []) or "Worldwide"), day(j.get("pubDate")),
                 j.get("applicationLink") or j.get("guid") or "") for j in jobs]
    if source == "arbeitnow":
        # Its answer holds the posting's text in description (HTML, in data), seen 1 Dec 2026.
        keep_texts(jobs, "description", lambda j: j.get("url"))
        return [(j.get("title", ""), j.get("company_name", ""), remote(j.get("location", "")), day(j.get("created_at")),
                 j.get("url", "")) for j in jobs if j.get("remote")]
    if source == "weworkremotely":
        out = []
        for item in re.findall(r"(?s)<item>(.*?)</item>", data if isinstance(data, str) else ""):
            def tag(name):
                m = re.search(rf"(?s)<{name}>(.*?)</{name}>", item)
                value = re.sub(r"(?s)^<!\[CDATA\[(.*)\]\]>$", r"\1", (m.group(1) if m else "").strip())
                return html.unescape(value).strip()
            company, _, title = tag("title").partition(": ")  # "Acme: Backend Engineer"
            link = tag("link")
            try:
                date = email.utils.parsedate_to_datetime(tag("pubDate")).date().isoformat()
            except (TypeError, ValueError):
                date = ""
            keep_text(link, tag("description"))
            out.append((title or company, company if title else "", remote(tag("region")), date, link))
        return out
    return []


def feed_urls(row, words):
    """The pages a feed is read from: one per term (remotive), per region (jobicy; with tag=, per region and tag), or
    the first pages."""
    source = row["source"]
    if source == "remotive":
        return [FEED_API[source].format(term=urllib.parse.quote(w)) for w in words]  # every term (0.101.0: 8)
    if source == "jobicy":
        geos = terms(row.get("place")) or ["europe", "emea", "anywhere"]
        if terms(row.get("tag")):
            return [JOBICY_TAG.format(geo=urllib.parse.quote(g), tag=urllib.parse.quote(t))
                    for g in geos for t in terms(row.get("tag"))]
        return [FEED_API[source].format(geo=urllib.parse.quote(g)) for g in geos]
    if source == "weworkremotely":
        return [FEED_API[source].format(board=urllib.parse.quote(row["board"]))] if row.get("board") else [WWR_ALL]
    if source == "himalayas":
        return [FEED_API[source].format(n=n) for n in range(0, 100, 20)]
    if source == "arbeitnow":
        return [FEED_API[source].format(n=n) for n in (1, 2, 3)]
    board = urllib.parse.quote(row.get("board", ""))
    if source == "remoterocketship":
        tech = "?techStack=" + urllib.parse.quote(row["tech"]) if row.get("tech") else ""
        return [FEED_API[source].format(board=board.lower(), slug=re.sub(r"[^a-z0-9]+", "-", jsenv.plain(w)).strip("-"))
                + tech for w in words]
    if source in ("himalayas-search", "workable-search"):
        return [FEED_API[source].format(board=board, term=urllib.parse.quote(w)) for w in words]
    return [FEED_API[source]]


SEEN_STATUS = {}  # a saved answer's ".status" codes used so far (tests): "429 200" answers 429, then the page
# A row whose pages were read in part (row id -> the fault of the first page not read): it stays due, so the next
# read starts at its own last read and nothing is skipped (30 Nov 2026: a feed's later terms were lost).
PARTIAL = {}
# The term of each answer text of a row searched per term (0.89.0, found_term): row id -> [term per text], in the
# texts' order; a text of no term is "". Example: a Remote Rocketship row's second title page -> its second title.
PAGE_TERMS = {}
# A posting's end date by link (0.89.0, ends): its source's own field (Himalayas' expiryDate) or its page's JSON-LD
# validThrough (own_page); else its text's date after "apply by", "closing date" or "deadline" (cascade.text_ends).
ENDS = {}
# The postings a cheap stage dropped before any is new (0.89.0, the funnel rows): (stage, reason, job id, title), for
# the row's terms and places (wanted), the title rules and the links seen before.
DROPS = []
DROP_ROWS = {}  # job id -> its line of drops.jsonl (drop, log_drops)
DROP_DAYS = 90  # how long a line stays there
LEFT_TEXTS = 60  # left-out postings' own pages read for their text in one run (left_texts)
BOARD_LEFT = []  # (posting, why) a feed's own fields left out (feed_postings), until its row notes them (drop)
NUMBERS = {}  # link -> (job numbers, team) a board's answer gave (keep_numbers)
LISTED = set()  # the link keys of every posting a source's answer listed, in the window or not (offers.py: both ads
# listed at once)
FOUND_LINKS = set()  # every posting's link found in the window: stage a's in, with the carried ones
LATE = set()  # the links of older postings (before a row's window) that pass today's places, terms and title rules
LOOK_BACK = searchterms.LOOK_BACK  # a feed's answer is looked at again this many days back, a board's whole


def saved_status(base):
    """The next HTTP code a saved answer stands for, or None: a .status file holds one code, or several in turn."""
    path = base + ".status"
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8-sig") as fh:
        codes = fh.read().split()
    n = SEEN_STATUS.get(path, 0)
    SEEN_STATUS[path] = n + 1
    code = int(codes[min(n, len(codes) - 1)])
    return code if code >= 400 else None


def fetch(url):
    """get(), with an HTTP error as Refused; a 429 waits RETRY_WAIT seconds and is tried once more."""
    for attempt in (1, 2):
        try:
            return get(url)
        except urllib.error.HTTPError as problem:
            if problem.code != 429 or attempt == 2:
                raise Refused(problem.code) from problem
            progress(f"{urllib.parse.urlparse(url).netloc} answered 429: once more in {RETRY_WAIT} s")
            time.sleep(RETRY_WAIT)


TITLE_LEFT = [0]  # postings the title rules left out this run (the left-out counts line)


def left_kind(why):
    """The reason a posting is left out, as the left-out counts line names it. Example: "repost of J7" -> "repost"."""
    rules = (("repost of ", "repost"), ("skipped for fit", "skipped for fit before"),
             ("(already in the tracker)", "seen before"), ("(found twice this run)", "found twice"),
             ("other-language role", "other language"), ("applications sent (its limit)", "employer's limit"),
             ("employer excluded", "employer excluded"), ("title rule: ", "title rule"),
             ("outside your places", "location"), ("location", "location"), ("hires only in", "location"),
             ("works ", "location"))
    return next((kind for words, kind in rules if words in why or why.startswith(words)), "other")


# The reason code of each kind of left_kind (0.67.0): what --add records beside the sentence. 0.89.0: an employer
# the records exclude (stage a) is recorded excluded; a carried posting the title rules leave out (stage c) a fit skip.
LEFT_CODES = {"repost": "repost", "skipped for fit before": "duplicate", "seen before": "duplicate",
              "found twice": "duplicate", "other language": "fit-hard", "employer's limit": "employer-limit",
              "employer excluded": "employer-excluded", "title rule": "fit-hard", "location": "location",
              "other": "other"}
OFFER_KINDS = ("repost", "skipped for fit before", "seen before", "found twice")  # an offer found again
# The stage of each kind (the funnel rows, 0.89.0): a, the free checks and the employer verdict; b, the place; c, the
# title. The row's terms and places (wanted) are c's and b's.
STAGE_OF = {"location": "b", "outside the row's places": "b", "title rule": "c", "other language": "c",
            "row's terms": "c"}


def left_code(why):
    """(code, detail) of a left-out sentence: the detail is the job id it names. Example: "repost of J7" ->
    ("repost", "J7"); "the same job as P1 (found twice this run)" -> ("duplicate", "P1")."""
    named = re.match(r"(?:repost of |the same job as )([^\s,]+)", why)
    return LEFT_CODES.get(left_kind(why), "other"), (named.group(1)[:60] if named else "")


def left_counts(left, title_left, seen_before):
    """{reason: n} for the left-out counts line, the title rules and the links seen before first."""
    out = {"title rule": title_left, "seen before": seen_before}
    for why in left.values():
        kind = left_kind(why)
        out[kind] = out.get(kind, 0) + 1
    return out


def progress(line):
    """One line on stderr at once, while the run goes on: the results on stdout stay as they are."""
    print(line, file=sys.stderr, flush=True)


LAST_CALL = {}  # source -> the time of its last call (feeds only: a board is one call per run)


def paced_fetch(source, url):
    """fetch() at most once every SOURCE_GAP seconds per feed."""
    rest = SOURCE_GAP - (time.monotonic() - LAST_CALL.get(source, -SOURCE_GAP))
    if rest > 0:
        time.sleep(rest)
    LAST_CALL[source] = time.monotonic()
    return fetch(url)


def rocketship_pages(row, words, from_dir=None):
    """Remote Rocketship: one page per title (with the row's stack). A page that answers 404 is that title's, never the
    row's: it is skipped with one line, and the row fails (searches.py fail) only when every page does. Seen 20 Nov:
    italy/jobs/staff?techStack=java answered 404. A title Remote Rocketship does not know gives the country's generic
    list of every remote job (0.46.2): skipped like a 404, never read as that title's postings. With --from, the n-th
    title reads the n-th saved page (remoterocketship-<board>.json, then -p2, -p3), and a page's .status file answers
    with that code."""
    out, missing, urls = [], 0, feed_urls(row, words)
    base = os.path.join(from_dir, f"remoterocketship-{row.get('board', '')}") if from_dir else ""
    held = held_titles(row)  # 0.88.0: no page in two runs in a row: not fetched until the person answers
    for n, url in enumerate(urls):
        if words[n] in held:
            continue
        try:
            if from_dir:
                page = base + ("" if n == 0 else f"-p{n + 1}")
                code = saved_status(page)
                if code:
                    raise Refused(code)
                with open(page + ".json", encoding="utf-8-sig") as fh:
                    text = fh.read()
            else:
                text = paced_fetch("remoterocketship", url)
            try:
                generic = next_data(text)["generic"]
            except ValueError:
                generic = False  # no __NEXT_DATA__: the page's own error comes when it is read
            if generic:
                missing += 1
                print(f"no Remote Rocketship page for that title: {url} gave the generic list of every remote job: "
                      f'drop that title from search {row.get("id")} (searches.py query {row.get("id")} "<the other '
                      'titles>"; searches.py suggest names them)')
                NO_PAGE.setdefault(row.get("id"), []).append(words[n])  # one row a cause, after every row (0.88.0)
                continue
            out.append(text)
            PAGE_TERMS.setdefault(row.get("id"), []).append(words[n])  # the page's title is its term (0.89.0)
        except Refused as problem:
            if problem.code == 404:
                missing += 1
                print(f"no Remote Rocketship page: {url}: drop that title or stack from search {row.get('id')} "
                      f'(searches.py query {row.get("id")} "<the other titles>")')
                NO_PAGE.setdefault(row.get("id"), []).append(words[n])
                continue
            if not out:
                raise
            print(f"remoterocketship: {url} not read ({problem}); {len(out)} page(s) kept")
            PARTIAL[row.get("id")] = problem
            break
        except (OSError, ValueError) as problem:
            if not out:
                raise
            print(f"remoterocketship: {url} not read ({problem}); {len(out)} page(s) kept")
            PARTIAL[row.get("id")] = problem
            break
    if urls and missing and missing == len([w for w in words if w not in held]):
        raise Refused(404)
    return out


NO_PAGE = {}  # row id -> the Remote Rocketship titles with no page in this collection (a 404 or the generic list)


def joined(ids):
    """Ids as a sentence names them: "146", "146 and 177", "146, 177 and 180"."""
    ids = [str(i) for i in ids]
    return ids[0] if len(ids) == 1 else ", ".join(ids[:-1]) + " and " + ids[-1]


def no_page_titles(rows_read):
    """After every row (0.88.0): each Remote Rocketship row read in a run is counted (searches.py no-page <id> <the
    run's start> "<title>" ...): a title with no page in two runs in a row is held, and asked once on the Questions
    page; the rest are one problem row, every search id named. Outside a run nothing is counted or logged."""
    begun = ""
    try:
        started = variants.open_run(variants.usage_rows(ENV)[1])
        begun = str(started.get("time") or "") if started else ""
    except (OSError, ValueError) as fault:
        print(f"the usage log not read ({type(fault).__name__}): no Remote Rocketship title counted in this run",
              file=sys.stderr)
    newly = {}  # row id -> titles held now
    for row in rows_read:
        if row.get("source") != "remoterocketship" or not begun:
            continue
        mine = NO_PAGE.get(row["id"], [])
        if not mine and not row.get("no_page"):
            continue
        try:  # a count that fails costs its row's count, never the collection
            said = run("searches.py", "no-page", str(row["id"]), begun, *mine)
        except SystemExit as fault:
            print(f"not counted: search {row['id']}: {fault.code}")
            note_problem(f"search {row['id']}: its titles with no page not counted ({str(fault.code)[:120]})",
                         "nothing now: the next run counts them again", key=f"search: no-page {row['id']}")
            continue
        for line in said.splitlines():
            print(line)
            if line.startswith("held: "):
                title = line.split('"')[1]
                newly.setdefault(row["id"], []).append(title)
                ask = (f'Search {row["id"]}: Remote Rocketship has no page for "{title}". Give other titles, or drop '
                       "it?")
                try:
                    print(run("questions.py", "add", "general", ask, "options=titles:I give other titles|drop:Drop that "
                              "title", f"detail=searches.py query {row['id']} with the titles; searches.py release "
                              f'{row["id"]} "{title}" fetches it again').splitlines()[0])
                except SystemExit as fault:
                    # Never held unasked: the title is released, fetched and counted again; the page row names it.
                    print(f"not asked: {fault.code}")
                    newly[row["id"]].remove(title)
                    try:
                        print(run("searches.py", "release", str(row["id"]), title).strip())
                    except SystemExit as again:
                        print(f"not released: {again.code}")
    pages = [(rid, t) for rid, titles in NO_PAGE.items() for t in titles if t not in newly.get(rid, [])]
    if pages:
        ids = list(dict.fromkeys(rid for rid, _ in pages))
        note_problem(f"no Remote Rocketship page: {len(pages)} page{'s' if len(pages) > 1 else ''} of search"
                     f"{'es' if len(ids) > 1 else ''} {joined(ids)}",
                     'searches.py query <id> "<the other titles>" for each (searches.py suggest names them)',
                     key="search: no Remote Rocketship page")


def older_than(text, start):
    """True when a Himalayas search page ends the reading: no posting on it, or its oldest one is from before the
    window's start (the next page is older still). Example: a page whose oldest posting is dated the day the window
    starts reads on."""
    try:
        jobs = json.loads(text).get("jobs") or []
    except (ValueError, AttributeError):
        return True
    dates = [d for d in (day(j.get("pubDate")) for j in jobs if isinstance(j, dict)) if d]
    # One day of margin, as main's own date test: a posting's date is its source's day.
    return not jobs or (bool(dates) and min(dates) < (start - datetime.timedelta(days=1)).date().isoformat())


def linkedin_keywords(words):
    """The search's terms as one LinkedIn query: each term of two or more words quoted, the terms joined with OR, so a
    posting with any one of them matches (0.46.0; before, "a, b" asked LinkedIn for the words of every term, and a
    row with no terms of its own read every job in its place). Example: ["engineering manager", "CTO"] ->
    '"engineering manager" OR CTO'."""
    return " OR ".join(f'"{w}"' if " " in w else w for w in (str(w).strip() for w in words) if w)


def answers(row, from_dir, start, words=(), chrome=None):
    """The source's answer texts for this search: one for a board or a LinkedIn row (its page saved from Chrome in
    the chrome folder, never fetched), a feed's pages."""
    source, board = row["source"], row.get("board", "")
    PARTIAL.pop(row.get("id"), None)
    PAGE_TERMS.pop(row.get("id"), None)
    if source == "linkedin" and not from_dir:
        path = os.path.join(chrome, f"{row['id']}.json") if chrome else ""
        if not path or not os.path.isfile(path):
            raise OSError("not read in Chrome (linkedin.py plan; references/sites/linkedin-search.md)")
        with open(path, encoding="utf-8-sig") as fh:
            text = fh.read()
        try:  # a page written by hand: a broken one costs only its own row, never the run
            page = json.loads(text)
        except ValueError:
            page = None
        if not isinstance(page, dict) or not isinstance(page.get("postings"), list):
            raise ValueError(f"{path}: not a {{\"postings\": [...]}} page")
        # The place the page showed when its list was read (0.88.0: the page sets its place in a dropdown, whatever
        # the address says): another place's list is no read of this row. By the page's geoId when the page and the
        # row both hold one (LinkedIn names a place its own way: "Munich" for a row "München"), else by the names. A
        # page that records neither is read as before.
        shown, seen, own = page.get("place"), str(page.get("geo") or ""), str(row.get("geo") or "")
        if seen and own:
            if seen != own:
                raise ValueError(f"{os.path.basename(path)}: the page showed geoId {seen} "
                                 f"({' '.join(str(shown or '').split())}), not the row's geoId {own}")
            # The row's own place, as LinkedIn names it (0.88.0): "Munich" for a row "München" counts as the row's
            # place when its cards are filtered (geo_place).
            name = " ".join(str(shown or "").split(",")[0].split())
            if name:
                GEO_PLACE[row["id"]] = name
        elif shown is not None and not same_place(row.get("place", ""), str(shown)):
            raise ValueError(f"{os.path.basename(path)}: the page showed {' '.join(str(shown).split())!r}, not the "
                             f"row's place {row.get('place', '')!r}")
        return [text]
    if source == "remoterocketship":
        return rocketship_pages(row, list(words), from_dir)
    if from_dir:
        base = os.path.join(from_dir, f"{source}-{board or ('feed' if source in FEEDS else 'search')}")

        def saved():
            code = saved_status(base)
            if code:
                raise Refused(code)
            pages = [base + ("." if n == 1 else f"-p{n}.") + "json" for n in (1, 2, 3)]
            out = []
            for path in pages[:1 if source not in FEEDS else 3]:
                if os.path.isfile(path):
                    with open(path, encoding="utf-8-sig") as fh:
                        out.append(fh.read())
            if not out:
                raise OSError(f"no saved answer {pages[0]}")
            return out
        return saved()
    if source in FEEDS:
        out = []
        # A page of a source searched per term is that term's (PAGE_TERMS: found_term, 0.89.0).
        per_term = source in ("remotive", "himalayas-search", "workable-search")
        page_terms = PAGE_TERMS.setdefault(row.get("id"), [])
        for n_url, url in enumerate(feed_urls(row, list(words))):
            term = list(words)[n_url] if per_term and n_url < len(words) else ""
            try:
                text = paced_fetch(source, url)
            except (Refused, OSError, ValueError) as problem:
                if not out:
                    raise
                print(f"{source}: {url} not read ({problem}); {len(out)} page(s) kept")
                PARTIAL[row.get("id")] = problem
                break  # a later page that fails ends the feed; the pages read are kept, the row stays due
            out.append(text)
            page_terms.append(term)
            # A Himalayas search reads on while a page is new enough (HIMALAYAS_PAGES), LOOK_BACK days back at least.
            n, back = 1, min(start, datetime.datetime.now() - datetime.timedelta(days=LOOK_BACK))
            while source == "himalayas-search" and n < HIMALAYAS_PAGES and not older_than(text, back):
                n += 1
                try:
                    text = paced_fetch(source, f"{url}&page={n}")
                except (Refused, OSError, ValueError) as problem:
                    # A deeper page ends this term only; a refusal ends the feed, as on a first page.
                    print(f"{source}: {url}&page={n} not read ({problem}); {len(out)} page(s) kept")
                    PARTIAL[row.get("id")] = problem
                    if isinstance(problem, Refused) and problem.code == 429:
                        return out
                    break
                out.append(text)
                page_terms.append(term)
        return out
    if source == "smartrecruiters":
        return smartrecruiters_pages(row)
    return [fetch((API_EU if row.get("region") == "eu" and source in API_EU else API)[source].format(
        board=urllib.parse.quote(board)))]


def smartrecruiters_pages(row):
    """A SmartRecruiters board's answers, page by page until its totalFound (30 Nov 2026: one call read the first page
    only), SOURCE_GAP apart. A later page not read, or postings left at SMARTRECRUITERS_PAGES, keep the pages read,
    and the row stays due (PARTIAL)."""
    out, offset = [], 0
    while True:
        if len(out) >= SMARTRECRUITERS_PAGES:
            print(f"smartrecruiters: {row.get('board', '')}: {total - offset} postings left after "
                  f"{SMARTRECRUITERS_PAGES} pages; {len(out)} page(s) kept")
            PARTIAL[row.get("id")] = f"{SMARTRECRUITERS_PAGES} pages read of {total} postings"
            break
        url = API["smartrecruiters"].format(board=urllib.parse.quote(row.get("board", "")), limit=SMARTRECRUITERS_PAGE,
                                            n=offset)
        try:
            text = paced_fetch("smartrecruiters", url)
        except (Refused, OSError, ValueError) as problem:
            if not out:
                raise
            print(f"smartrecruiters: {url} not read ({problem}); {len(out)} page(s) kept")
            PARTIAL[row.get("id")] = problem
            break
        out.append(text)
        try:
            total = int(json.loads(text).get("totalFound") or 0)
        except (ValueError, AttributeError, TypeError):
            break  # no page of the source's: parse says so
        offset += SMARTRECRUITERS_PAGE
        if offset >= total:
            break
    return out


def own_page(url, from_dir, pid):
    """(places, text) from a posting's own page: Ashby's location and secondary locations and Greenhouse's location
    from their APIs, else the page's text alone. With --from: the board's saved answer (ashby-<board>.json),
    greenhouse-job-<id>.json, or page-<posting id>.html. Raises Refused, OSError or ValueError when unread.
    A Greenhouse answer that holds the form's questions also fills FORMS for the posting's link."""
    def read(name, live_url):
        if from_dir:
            with open(os.path.join(from_dir, name), encoding="utf-8-sig") as fh:
                return fh.read()
        return paced_fetch("page:" + urllib.parse.urlparse(live_url).netloc, live_url)
    m = re.search(r"jobs\.ashbyhq\.com/([^/?#]+)/([0-9a-f-]{36})", url)
    if m:
        board = json.loads(read(f"ashby-{m.group(1)}.json", API["ashby"].format(board=m.group(1))))
        job = next((j for j in board.get("jobs", []) if j.get("id") == m.group(2)), None)
        if not job:
            raise ValueError("not on the Ashby board (closed?)")
        places = [job.get("location")] + [x.get("location") for x in job.get("secondaryLocations") or []]
        remote = job.get("isRemote") or str(job.get("workplaceType", "")).lower() == "remote"
        places = [p if not remote or "remote" in p.lower() else "Remote, " + p for p in places if p]
        return places, job.get("descriptionPlain") or ""
    m = re.search(r"greenhouse\.io/([^/?#]+)/jobs/(\d+)", url)
    if m:
        # ?questions=true: the same answer also holds the form's questions (FORMS), at no other call. An EU board
        # answers on the EU host.
        host = "boards-api.eu.greenhouse.io" if ".eu." in urllib.parse.urlparse(url).netloc.lower() \
            else "boards-api.greenhouse.io"
        d = json.loads(read(f"greenhouse-job-{m.group(2)}.json",
                            f"https://{host}/v1/boards/{m.group(1)}/jobs/{m.group(2)}?questions=true"))
        try:
            found = greenhouse_form(d)
        except Exception:  # noqa: BLE001 (a form in a shape nobody expects: no form, and the location check goes on)
            found = None
        if found:
            FORMS[url] = found
        return [(d.get("location") or {}).get("name", "")], re.sub(r"<[^>]+>", " ", html.unescape(d.get("content") or ""))
    page = read(f"page-{pid}.html", url)
    if cascade.ld_ends(page):  # its end date (0.89.0): the page's JSON-LD validThrough, read before scripts go
        ENDS[url] = cascade.ld_ends(page)
    page = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", page)
    return [], re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page)))


def places_in(found):
    """The places of a list ONLY_IN or REMOTE_IN found. Example: "India / Europe" -> ["India", "Europe"]."""
    return [x for x in re.split(_AND, found) if x.strip()]


def nameable(place, regions):
    """True when a place ONLY_IN or REMOTE_IN found names one the check knows: its last comma part, whole, is a
    country, region or US state (NAMED_PLACES, ABBREVIATIONS), or one of PLACES, NOT_PLACES or the remote regions. A
    false "outside your places" loses a job unseen; a false pass costs one fit check. Examples: "Turin, Italy" ->
    True; "Full", "Chad Smith", "Mali Software" and "Jordan, Senior Engineer" -> False."""
    last = place.split(",")[-1].strip(" .")
    if ABBREVIATIONS.fullmatch(last):
        return True
    known = NAMED_PLACES | {country_named(p) for p in PLACES + NOT_PLACES + list(regions)}
    return bool({" ".join(jsenv.plain(last).split()), " ".join(country_named(last).split())} & known)


def named_matches(pattern, text, regions):
    """The places of each match of pattern in text, a match left out whole when one of its members is no place the
    check can name (nameable): "Remote - Lisbon / India" says nothing, as "Lisbon" alone would. Each match a list."""
    out = []
    for m in pattern.finditer(text):
        members = [x.strip().rstrip(".") for x in places_in(m.group(1))]
        if members and all(nameable(x, regions) for x in members):
            out.append(members)
    return out


def everywhere(place):
    """True when a place names every place ("Remote, Worldwide", "Global", "Anywhere"): never outside."""
    return title_has(place, list(EVERYWHERE))


def location_out(p, from_dir, regions):
    """Why the posting's own page puts it outside the person's places, or "": every place it names is outside them
    (Ashby, Greenhouse, "Remote - Poland" in its text), it must be based in another country, or it works US hours.
    A page that cannot be read leaves the posting in: the fit check reads it."""
    try:
        places, text = own_page(p["url"], from_dir, p["id"])
    except (Refused, OSError, ValueError):
        return ""
    return text_out(places, text, regions)


def text_out(places, text, regions):
    """Why a posting's own places and text put it outside the person's places, or "" (location_out's rule; stage b
    reads it on a saved text too, the places being its location lines, 0.89.0)."""
    named = [x for x in places if x] + ["Remote, " + x for found in named_matches(REMOTE_IN, text, regions)
                                        for x in found]
    if named and not any(place_ok(x, PLACES, regions) or everywhere(x) for x in named):
        return "location on its own page: " + "; ".join(dict.fromkeys(named))
    only = [x for found in named_matches(ONLY_IN, text, regions) for x in found]
    if only and not any(place_ok("Remote, " + x, PLACES, regions) or everywhere(x) for x in only):
        return "hires only in " + ", ".join(dict.fromkeys(only))
    zones = TIME_ZONES.search(text)
    # "some overlap with US hours" asks for a few shared hours, not US working hours; "full overlap" asks for them.
    near = text[max(0, zones.start() - 60):zones.end() + 20] if zones else ""
    overlap = re.search(r"(?i)\boverlap", near) and not re.search(r"(?i)\b(full|fully|complete|completely|entire)\s+"
                                                                  r"overlap|\boverlap\s+(fully|completely)\b", near)
    # "across European and US time zones" names US hours beside others; "customers in US time zones; you work CET"
    # names another working zone near it: neither is US working hours (0.101.0).
    joined = zones and ZONE_JOINED.search(text[max(0, zones.start() - 40):zones.start()])
    other = zones and OTHER_ZONE.search(text[max(0, zones.start() - 80):zones.end() + 80])
    if zones and not overlap and not joined and not other and not place_ok("Remote, US", PLACES, regions):
        return "works " + zones.group(0)
    return ""


RULE_KEYS = ("forms_out", "low", "level", "senior", "senior_need", "senior_no", "no", "soft_no", "need")
# "Team lead" counts only next to an engineering word (18 Nov: customer-success and operations team leads came in).
TEAM_LEAD = re.compile(r"(?i)\bteam[\s-]*lead(?:er)?\b")
ENGINEERING = re.compile(r"(?i)\b(engineer\w*|develop\w*|software|backend|back-end|frontend|front-end|full[- ]?stack|"
                         r"platform|devops|data|tech\w*|security|java|kotlin|cloud|infrastructure|qa|sre|it)\b")


def title_rules(env):
    """The person's title rules (SEARCH_RULES, default apply/search-rules.json), compiled; {} when there are none.
    Each value is a regular expression, matched whatever the case and the accents (TitleRule), or a list of them.
    Example: {"no": "sales|marketing"}."""
    path = searchterms.rules_path(env)
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8-sig") as fh:
            raw = json.load(fh)
        return {k: TitleRule(raw[k]) for k in RULE_KEYS if raw.get(k) and rule_text(raw[k])}
    except (OSError, ValueError, TypeError, AttributeError, re.error) as problem:
        sys.exit(f"{path}: not readable as title rules (a JSON object of regular expressions): {problem}")


def title_out(title, rules, software=False):
    """Why the title rules leave a title out before any text is read, or "". In order: another language's title
    form, a level too low, no level word, a word to drop, a soft word without an engineering word, a "senior"-only
    title outside senior_need or inside senior_no, no engineering word; then, for a software profile (software), the
    plugin's own rule: a non-software engineering discipline (cascade.discipline_out, 0.89.0)."""
    why = person_title_out(title, rules)
    return why or (cascade.discipline_out(title) if software else "")


def person_title_out(title, rules):
    """title_out by the person's own title rules alone."""
    return title_rule(title, rules)[1]


VECTORS = [None]  # the vector gate's judge of this run's titles (vectors.py, VECTOR_GATE=on, 0.125.0), else None
NEAR_LEFT = "near the titles you left out"


def title_stop(title, rules, software, job, log=True):
    """title_out for a search run. With the vector gate on (VECTORS), only the title rules' sure keys and the
    discipline rule decide by words; any other title is out when it is nearest to titles a reader left out. log
    False: a posting the run passes over anyway, no line in vector-drops.jsonl. Example: "Accounting Engineering
    Manager", out by the word accounting before, goes on."""
    gate = VECTORS[0]
    if gate is None:
        return title_out(title, rules, software)
    key, why = title_rule(title, rules)
    why = why if key in vectors.SURE else cascade.discipline_out(title) if software else ""
    if why:
        return why
    near = gate.titles_out([title]).get(title)
    return NEAR_LEFT if near and (not log or gate.note(job, "title", title, *near)) else ""


def title_rule(title, rules):
    """(the key of the person's title rule that leaves the title out, why), or ("", ""): the key is "" for the team
    lead rule, which is the plugin's own. Example: "Solution Architect" under the default rules -> ("no", "a word you
    drop")."""
    def has(key):
        return key in rules and rules[key].search(title)
    if has("forms_out"):
        return "forms_out", "title in another language"
    if has("low"):
        return "low", "level too low"
    if TEAM_LEAD.search(title) and not (has("need") or ENGINEERING.search(title)):
        return "", "a team lead without an engineering word"
    if ("level" in rules or "senior" in rules) and not (has("level") or has("senior")):
        return "level", "no level word"
    if has("no"):
        return "no", "a word you drop"
    if has("soft_no") and not has("need"):
        return "soft_no", "a word you drop (no engineering word)"
    if has("senior") and not has("level") and (("senior_need" in rules and not has("senior_need")) or has("senior_no")):
        return "senior", "senior title outside your stack"
    if "need" in rules and not has("need"):
        return "need", "no engineering word"
    return "", ""


LEVEL_RULES = ("low", "level", "senior")  # a level left out is the rule's own purpose: no term asks for it


def rule_against(title, words, rules):
    """(a search term, the title rule's key, what the rule matched) when a title rule leaves out a title that one of
    the terms asks for, else None (0.103.0): the title is the term itself, its level, work mode and gender tag aside,
    or the rule matches the term's own words. The rule still counts: this only warns. Examples, under the default
    rules: "Senior Solution Architect (m/w/d)" for the term "solution architect" -> ("solution architect",
    "forms_out", "m/w/d"); "Java Trainer" for "java" -> None."""
    key = title_rule(title, rules)[0]
    if not key or key in LEVEL_RULES:
        return None
    role = jsenv.plain(searchterms.role_of(reposts.TAGS.sub(" ", title)))
    for w in words:
        hit = rules[key].search(w) if key in ("no", "soft_no") else None
        if title_has(title, [w]) and (hit or role == jsenv.plain(w)):
            hit = hit or (None if key == "need" else rules[key].search(title))
            return w, key, hit.group(0) if hit else ""
    return None


def against_lines(against):
    """The warning's lines, one a rule and what it matched, with its searches, terms, count and an example.
    Example: 'title rule "no" (solution architect) leaves out 2 titles your searches ask for: search 12 "solution
    architect"; example "Solution Architect". The rule still counts: ...'."""
    out = []
    for (key, what), hits in sorted(against.items()):
        asked = {}
        for row_id, term, _ in hits:
            asked.setdefault(term, set()).add(row_id)
        n = len({t for _, _, t in hits})
        what = " ".join(what.split())
        out.append(f'title rule "{key}"' + (f" ({what})" if what else " (no such word in the title)")
                   + f" leaves out {n} title{'s' if n > 1 else ''} your searches ask for: "
                   + "; ".join(f'search {joined(sorted(ids))} "{term}"' for term, ids in sorted(asked.items()))
                   + f'; example "{hits[0][2]}". The rule still counts: change it in the title rules, or remove the '
                     "term from the search")
    return out


def rank(row):
    """The order sources are read and the funnel is filled in (18 Nov real fits): boards and remote feeds first,
    then LinkedIn in any work mode (a city), then LinkedIn remote searches."""
    if row.get("source") != "linkedin":
        return 0
    return 2 if row.get("mode") == "remote" else 1


def fault(problem):
    """A file's fault in a line: its type, and a JSONDecodeError's line and column. Example: "JSONDecodeError at
    line 3 column 5"."""
    if isinstance(problem, json.JSONDecodeError):
        return f"{type(problem).__name__} at line {problem.lineno} column {problem.colno}"
    return type(problem).__name__


def saved_searches(env):
    """(rows, holds) of the saved searches (SEARCHES), read as searches.py reads them (recordlib: a BOM is read);
    ([], {}) when there is no file. A file that is no JSON, or holds no "searches" list, ends in one line."""
    import recordlib
    try:
        data, _ = recordlib.load(env, "searches", {"searches": []})
    except ValueError as problem:
        sys.exit(f"{recordlib.shown(env, recordlib.path(env, 'searches'))}: not readable JSON ({fault(problem)})")
    if not isinstance(data, dict) or not isinstance(data.get("searches"), list):
        sys.exit(f'{recordlib.shown(env, recordlib.path(env, "searches"))}: not saved searches (a JSON object with a '
                 '"searches" list)')
    holds = data.get("holds")
    return [r for r in data["searches"] if isinstance(r, dict)], holds if isinstance(holds, dict) else {}


def saved_rows(env):
    """Every saved search row (SEARCHES), for the rank and remote check of postings carried from earlier runs."""
    return saved_searches(env)[0]


PLACES, NOT_PLACES = [], []  # from job-search.env in main()


def remote_gate(row, location):
    """True when a LinkedIn remote search's posting must say remote work in its text to go on. A posting in a place
    the person takes in any work mode needs no such word (0.46.6; seen 21 Nov: hybrid postings in the scope's own
    any_mode_places city were left out by a remote search). Example: "Lisbon, Portugal (Hybrid)" with any_mode_places
    Lisbon goes on. Neither does one placed exactly in one of the row's own places, as for a country row the country
    itself with no city (0.48.0; seen 23 Nov: the remote filter's country-level postings were remote, its city ones
    were not; LinkedIn names a city with its region and country). Example: "Italy" for a row place Italy."""
    if row.get("source") != "linkedin" or row.get("mode") != "remote":
        return False
    where = jsenv.plain(location or "")
    any_mode = bool(PLACES) and "remote" not in where and place_has(where, PLACES) and not place_has(where, NOT_PLACES)
    country = country_named(where).strip() in [country_named(t) for t in terms(row.get("place"))]
    return not (any_mode or country)


def load_places(env, day=None, scope=None):
    """Set PLACES and NOT_PLACES from job-search.env, then the master record's search scope field by field (one
    missing keeps the env's); return the regions a remote posting must name. day: the scope in force that day
    (trackerlib.scope_in, 0.118.0: a recorded job by its found date; none: today's, as the daily search reads it);
    scope: the search scope already read (trackerlib.search_scope), so a caller judging many days reads it once."""
    global PLACES, NOT_PLACES
    got = scope_in(search_scope(env) if scope is None else scope, day)
    regions = got["remote_regions"] if got["remote_regions"] is not None else terms(env.get("REMOTE_REGIONS"))
    PLACES = got["any_mode_places"] if got["any_mode_places"] is not None else terms(env.get("PLACES"))
    NOT_PLACES = got["not_places"] if got["not_places"] is not None else terms(env.get("NOT_PLACES"))
    return regions


def employer_of(row, company):
    """The name a posting goes under: its own employer on LinkedIn and the feeds; on a board the row's employer, else
    its site without "(<source>)" or a trailing "jobs" or "careers". A site named "Examplia (ashby)" loses its board
    too, or the employer check matches the board "Ashby". Example: a Greenhouse row "Acme careers" -> "Acme"."""
    if row.get("source") == "linkedin" or row.get("source") in FEEDS:
        return company or row.get("site", "")
    site = re.sub(r"\s*\(" + re.escape(row.get("source", "")) + r"\)\s*$", "", row.get("site", ""), flags=re.I)
    return row.get("employer") or re.sub(r"(?i)[\s-]+(jobs|careers|career site|careers page)$", "", site).strip()


def found_by(row):
    """A posting's found_by: script:<source>:<board>, else :feed for a feed, :search for LinkedIn. The discovery rule
    (DISCOVERY_ONLY) and the funnel's order read it. Example: "script:himalayas-search:Italy"."""
    return f"script:{row['source']}:{row.get('board') or ('feed' if row['source'] in FEEDS else 'search')}"


def searches_by_terms(row):
    """True when the row's terms are its search at the source (SEARCHING, or a Jobicy row with tag=), not only a
    title filter. Example: a LinkedIn row "java" asks LinkedIn for java; a Greenhouse row's terms filter its titles."""
    return row.get("source") in SEARCHING or (row.get("source") == "jobicy" and bool(terms(row.get("tag"))))


def wanted(row, title, place, role_terms, regions, rules=None):
    """A title must hold one of the search's terms (else ROLE_TERMS); the place one of its places. A remote posting
    passes only with one of its places or REMOTE_REGIONS in the same text, or as a bare "Remote".
    A row that searches by its terms (searches_by_terms) needs no term in the title when the person's title rules
    name an engineering word (need): those rules filter it (0.48.0; seen 23 Nov: a LinkedIn row "java" dropped
    "Senior Backend Developer", and 9 high fits a week were lost this way). Without such rules the terms filter.
    A row's own places narrow the person's places, never widen them: a posting that is not remote, found by a row
    that is not a remote search, must also be in one of PLACES (the scope's any_mode_places when set). A remote
    search's postings often name only a city. A place that names a hybrid or office part is not remote here. Seen 20
    Nov: LinkedIn city rows the person had dropped gave 89 of 103 postings out of scope. Example: a row "Berlin" with
    PLACES=Rome, Italy passes no "Berlin, Germany" and no "Berlin (Hybrid, remote 2 days)"."""
    own = terms(row.get("place"))
    if not title_wanted(row, title, role_terms, rules):
        return False
    if not place_ok(place, own or PLACES, regions):
        return False
    remote_only = remote_like(jsenv.plain(place))
    return not own or row.get("mode") == "remote" or remote_only or place_ok(place, PLACES, regions)


def title_wanted(row, title, role_terms, rules=None):
    """wanted()'s title part: the title holds one of the row's terms (else ROLE_TERMS), unless the row searches by
    its terms and the person's title rules name an engineering word (need). A posting it drops is counted as stage
    c's "row's terms"; one dropped by its place as stage b's "outside the row's places" (0.89.0)."""
    words = terms(row.get("query")) or role_terms
    return (searches_by_terms(row) and "need" in (rules or {})) or title_has(title, words)


def saved_text(p, postings):
    """A posting's own text: this run's (TEXTS), else its saved text file (<postings>/<id>.md); "" with none."""
    text = TEXTS.get(p["url"], "")
    path = os.path.join(postings, p["id"] + ".md")
    if not text and os.path.isfile(path):
        try:
            with open(path, encoding="utf-8-sig") as fh:
                text = fh.read()
        except (OSError, ValueError):
            text = ""
    return text


def place_verdict(p, text, regions):
    """Stage b (0.89.0, lesson 274): ("in", "out" or "unclear", why) of a posting's place, whoever found it. Its own
    text first, when saved: its location lines and remote words outside the person's places (text_out) put it out.
    Then its labels (its location, PLACES_OF): one in the person's places is in, and so is a new posting, which passed
    its row's places (wanted). A text whose location lines or remote words name one of their places or a remote
    region they accept is in (0.52.0: a lead labelled "Remote, Germany" whose text says "Remote - European Union").
    A label outside them is out when a script found the posting (the board's own data) or when neither its labels
    nor its text state remote work; the rest, a posting with no label and no text among them, is unclear: the model
    stage reads it. Example: an agent's lead "Berlin, Germany" with no text, PLACES Rome -> out.
    An unclear verdict's why names its branch (UNCLEAR, 0.118.0; the verdicts are as before): a hybrid or office
    job naming no place, no place named, remote with no region named, a remote label outside the places from
    another finder. Example: no location, a text with "fully remote" and no region -> ("unclear", "remote without
    region")."""
    flat = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    lines = cascade.location_lines(text) if text else []
    if text:
        why = text_out(lines, flat, regions)
        if why:
            return "out", why
    places = PLACES if p.get("places") is None else p["places"]
    labels = [x for x in dict.fromkeys([p.get("location") or ""] + PLACES_OF.get(p["url"], [])) if x]
    office = office_verdict(labels, lines)
    if office:
        return office
    if p.get("wanted") or any(place_ok(x, places, regions) or everywhere(x) for x in labels):
        return "in", ""
    named = lines + ["Remote, " + x for found in named_matches(REMOTE_IN, flat, regions) for x in found]
    if any(place_ok(x, PLACES, regions) or everywhere(x) for x in named):
        return "in", ""
    remote = any(remote_like(jsenv.plain(x)) for x in labels) or bool(REMOTE_WORDS.search(flat))
    if labels and (str(p.get("found_by") or "").startswith("script:") or not remote):
        return "out", "outside your places: " + labels[0]
    return "unclear", UNCLEAR[3] if labels else UNCLEAR[2] if remote else UNCLEAR[1]


# place_verdict's unclear branches (0.118.0), as fitbench.py filter counts them.
UNCLEAR = ("office with no place named", "no place named", "remote without region", "remote label from another finder")
MODE_WORDS = re.compile(r"(?i)\(?\s*\b(?:hybrid|on[- ]?site|in[- ]office|office[- ]based)\b[^,;)]*\)?")


def office_verdict(labels, lines):
    """0.95.0 (seen 11 Dec: a hybrid posting outside the scope passed on its text's partial remote work and was
    graded): a posting whose labels, else its location lines, read hybrid or on-site (trackerlib.mode_key) is judged
    by its office places alone, against PLACES (the scope's any-mode places): ("in", "") when one passes, ("out",
    why) when none does, ("unclear", UNCLEAR[0]) when none names a place. Remote words, a remote region in its text
    and a remote search row (wanted) do not put it in. None for any other posting. Example: "Milan, Italy (Hybrid)" with
    PLACES Rome -> out; "Rome, Italy (Hybrid)" -> in."""
    source = labels if mode_key(" ".join(labels)) in ("hybrid", "on-site") else \
        lines if not labels and mode_key(" ".join(lines)) in ("hybrid", "on-site") else None
    if source is None:
        return None
    named = [p for p in (" ".join(MODE_WORDS.sub(" ", x).split()).strip(" ,;-") for x in source) if p]
    if not named:
        return "unclear", UNCLEAR[0]
    if any(place_ok(x, PLACES, []) for x in named):
        return "in", ""
    return "out", "a hybrid or office job outside your places: " + named[0]


def remote_like(where):
    """A place that is remote, or names only regions ("Europe", "EMEA; Worldwide": no city or country), with no
    hybrid or office part. 0.46.0: a region-only place was read as an office place and dropped. "Berlin, EMEA" is
    no region-only place."""
    if re.search(r"\b(hybrid|office|on-?site)\b", where):
        return False
    region_only = bool(WIDE.search(where)) and not re.sub(r"[\s,;/|()&+.\-–]+|\band\b", "", WIDE.sub("", where))
    return "remote" in where or region_only


def place_ok(place, places, regions):
    """A place the person ruled out (NOT_PLACES) never passes, even inside a place they accept ("Turin, Italy" with
    Turin ruled out); then the place must hold one of places, where a remote or region-only posting needs one of
    places or regions. "Full Remote", "Fully remote" and "100% remote" read as "Remote" (0.46.6: they were dropped).
    Each place by any of its names (trackerlib.place_has, 0.106.0): "Remote, Türkiye" passes PLACES Turkey."""
    where = FULL_REMOTE.sub("remote", jsenv.plain(place))
    if place_has(where, NOT_PLACES):
        return False
    if "remote" in where or remote_like(where):
        return where.strip(" ()-") == "remote" or place_has(where, places + regions)
    return not places or place_has(where, places)


def run(script, *more, none_written_ok=False):
    """The script's output; its failure ends this script. none_written_ok: a --file command that could write no line
    (each line named in its output) is no failure."""
    # -X utf8: the child writes UTF-8 on any code page (seen: a cp1252 child's "München" read as no output at all).
    cmd = cli.child(os.path.join(HERE, script), *more, "--env", ENV.file)
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode == 3:  # STALE (recordlib): another command wrote the file meanwhile; once more, on the new one
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode and none_written_ok and "no line could be written" in (res.stderr or ""):
        return res.stdout or ""
    if res.returncode or res.stdout is None:
        sys.exit(f"{script} {' '.join(more[:2])} failed: {(res.stderr or 'no output').strip()[-300:]}")
    return res.stdout


def save_text(path, p, text):
    """A posting's text from a board's list, in fetch_jd.py --posting's form."""
    d = datetime.date.today()
    body = re.sub(r"\n{3,}", "\n\n", text).strip()
    recordlib.write_file(path, f"# Job description: {p['company']} - {p['title']}\n\n- **Source:** {p['url']}\n"
                               f"- **Fetched:** {d.day} {d:%b %Y} (the posting can change or close later)\n\n{body}\n")


def formed_ids(printed):
    """The job ids whose form fetch_jd.py --posting saved, from the lines it printed.
    Example: "G1 form saved: 6 questions -> G1.questions.json" -> {"G1"}; "G2 form not read ..." -> none."""
    return {line.partition(" form saved: ")[0] for line in printed.splitlines() if " form saved: " in line}


def owed_start(row):
    """The window's start a row never read whole still owes (its since, written by searches.py owe; cleared by done),
    or None. A row without it, or with a value that is no date, starts as before."""
    try:
        return datetime.datetime.fromisoformat(str(row.get("since") or "")[:16]) if row.get("since") else None
    except ValueError:
        return None


def row_start(row, run_start, by_hand=False):
    """Where a row's window starts: at its own last read, so a search that stayed due over runs (refused, down) skips
    nothing; one never read whole at the window it still owes (since, searches.py owe); one never read at all LOOK_BACK
    days back, or at the run's window when that is earlier (0.103.0: a new search saw only what was published since the
    last run). by_hand (--since): the window given wins over a later start."""
    last = str(row.get("last_checked") or "")
    start = owed_start(row) or (datetime.datetime.fromisoformat(last[:16]) if last[:10] else None)
    if start is None:
        return run_start if by_hand else min(run_start, datetime.datetime.now() - datetime.timedelta(days=LOOK_BACK))
    return min(start, run_start) if by_hand else start


def log_rows(env):
    """The usage log's rows for the window's start. A log that cannot be read (a half-written line, a row that is no
    object or has no time) is said in one line, and the window takes its default: never a fault of --since."""
    try:
        rows = usage_rows(env)[1]
        runs(rows)
        return rows
    except (OSError, ValueError, AttributeError, KeyError, TypeError) as problem:
        print(f"usage log: not readable ({type(problem).__name__}): a search never read starts {LOOK_BACK} days back")
        return []


def window_start(since, rows_of_log):
    """The run's window: --since, else from the last finished run's start, else 7 days back. A row reads from its own
    last read, one never read LOOK_BACK days back (row_start)."""
    if since:
        return datetime.datetime.fromisoformat(since[:16])
    done = runs(rows_of_log)
    if done:
        return datetime.datetime.fromisoformat(done[-1][0][:16])
    return datetime.datetime.now() - datetime.timedelta(days=7)


def refused(row, refusals):
    """Counts a 429 of the row's source; SOURCE_REFUSALS in a row hold it: not tried again each run, and the person is
    asked at once (0.50.3; seen 27 Nov: LinkedIn answered 429 on every row, run after run)."""
    refusals[row["source"]] = refusals.get(row["source"], 0) + 1
    if refusals[row["source"]] == SOURCE_REFUSALS:
        cause = f"{SOURCE_REFUSALS} refusals in a row (HTTP 429), {datetime.date.today().isoformat()}"
        run("searches.py", "hold", row["source"], cause)
        print(f"HELD {row['source']}: {cause}: tell the person now, in the chat and on the Questions page")
        note_problem(f"HELD {row['source']}: {cause}", f"searches.py release {row['source']} once it answers again")


def note_problem(what, do, key=""):
    """A problem of the open run (variants.note, step "search"), with its fix (0.88.0: every row has one); none
    outside a run, and a log that cannot take it is one stderr line, never a stop."""
    if "ENV" in globals():  # set once the env file is read
        variants.note(ENV, "search", what, do, key=key)


def job_id(url):
    """A posting's job id from its link: "P" and the first 8 hex of the link's sha1. Example: "P1a2b3c4d"."""
    return "P" + hashlib.sha1(url.encode("utf-8")).hexdigest()[:8]


def new_job_id(url, taken):
    """job_id, or, when another job already has it (taken: the tracker's ids and this run's), 2 more hex digits
    until one is free (0.101.0: a clash made track.py add fail and ended the run). Example: "P1a2b3c4d" taken ->
    "P1a2b3c4d5e"."""
    digest, n = hashlib.sha1(url.encode("utf-8")).hexdigest(), 8
    while "P" + digest[:n] in taken and n < len(digest):
        n += 2
    taken.add("P" + digest[:n])
    return "P" + digest[:n]


def excluded_employers(postings):
    """Stage a (0.89.0): {posting id: note} of the postings whose employer the records exclude, by employer.py
    check's rule (employerlib.check_view, its note el.exclusion_note): read only, nothing recorded here. A records
    file that cannot be read turns this stage off for the run, with one line. Example: {"P1": "employer excluded:
    Defence"}."""
    out, notes = {}, {}
    try:
        rule_set, employers = el.check_inputs(ENV)  # employer.py check's own inputs, by one call
        for p in postings:
            name = p.get("company") or ""
            if name and name not in notes:
                view = el.check_view(ENV, name, rule_set, employers=employers)
                notes[name] = el.exclusion_note(view, rule_set) if view["verdict"] == "exclude" else ""
            if notes.get(name):
                out[p["id"]] = notes[name]
    except SystemExit as problem:
        print(f"the employer filter is off this run: {problem}")
        return {}
    return out


def stored_answers(job):
    """The model stages' answers a found job keeps from a run it waited in (its stage_answers, track.py sync --result),
    while dated within FIT_CACHE_DAYS days; else None (asked again). Example: {"date": "2026-12-01", "gaps": [],
    "must_haves": ["Go"]}."""
    got = job.get("stage_answers")
    if not isinstance(got, dict) or not isinstance(got.get("date"), str):
        return None
    since = (datetime.date.today() - datetime.timedelta(days=reposts.FIT_CACHE_DAYS)).isoformat()
    return got if got["date"][:10] >= since else None


def today_iso():
    return datetime.date.today().isoformat()


def drop(row, rule, posting, why="", word=""):
    """Note a posting (title, company, place, date, link) left out before any is new, for drops.jsonl: its first rule
    of the run alone. rule: "title rule", "row's terms", "outside the row's places" or "board's fields"; why: the
    title rule's own words; word: the text in the title that rule matched."""
    title, company, place, date, url = (str(x or "") for x in posting)
    if url:
        DROP_ROWS.setdefault(job_id(url), {
            "date": today_iso(), "id": job_id(url), "title": title, "company": company,
            "place": " / ".join(dict.fromkeys(x for x in [place] + PLACES_OF.get(url, []) if x)), "rule": rule,
            **({"why": why} if why else {}), **({"word": word} if word else {}), "search": row.get("id"),
            **({"posted": date} if date else {}), "link": url})


def title_word(title, rules):
    """The text of a title its title rule matched, "" for a rule that misses a word (no level word); in plain letters
    when only the plain title matched (0.104.0). Example:
    "Solution Architect" under a "no" of architect -> "Architect"."""
    key = title_rule(title, rules)[0]
    found = rules[key].search(title) if key in ("forms_out", "low", "no", "soft_no", "senior") else None
    return found.group(0) if found else ""


def log_drops(found):
    """drops.jsonl beside TRACKER (0.104.0): the run's left-out postings (DROP_ROWS), one JSON line each, a posting
    once. Its first line stays DROP_DAYS days; one a search takes now (found) has none. A line that cannot be read
    goes, with one line: "drops.jsonl: 1 unreadable lines left out". Example: {"date": "2026-12-17", "id": "P1",
    "title": "Solution Architect", "company": "Acme", "place": "Remote, EU", "rule": "title rule", "why": "a word you
    drop", "word": "Architect", "search": 12, "posted": "2026-12-16", "link": "https://..."}."""
    path = os.path.join(jobstore.records_dir(ENV), "drops.jsonl")
    oldest = (datetime.date.today() - datetime.timedelta(days=DROP_DAYS)).isoformat()
    taken, rows, before, bad = {job_id(p["url"]) for p in found}, {}, "", 0
    if os.path.isfile(path):
        with open(path, encoding="utf-8-sig", errors="replace") as fh:
            before = fh.read()
    for line in before.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            bad += line.strip() != ""
            continue
        if isinstance(row, dict) and row.get("id") and str(row.get("date") or "") >= oldest:
            rows.setdefault(str(row["id"]), row)
    if bad:
        print(f"drops.jsonl: {bad} unreadable lines left out")
    for pid, row in DROP_ROWS.items():
        rows.setdefault(pid, row)
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for pid, row in rows.items() if pid not in taken)
    if text != before:
        recordlib.write_file(path, text)


def keep_texts_of(new):
    """Save the text an answer carried of every new posting, whatever the run decided of it, never over a file that
    exists; how many."""
    saved = 0
    for p in new:
        file = os.path.join(postings_dir(ENV), p["id"] + ".md")
        if p["url"] in TEXTS and not os.path.isfile(file):
            save_text(file, p, TEXTS[p["url"]])
            saved += 1
    return saved


def left_texts(new, left, live=True):
    """The ad text of every new posting left out (0.104.0), so a later look at the rules can read it: from the
    answer, else (live) from its own page, LEFT_TEXTS at most. Returns the line to print, "" with nothing to say. A
    page that cannot be read stops nothing."""
    saved = keep_texts_of(new)
    lacking = [p for p in new if p["id"] in left
               and not os.path.isfile(os.path.join(postings_dir(ENV), p["id"] + ".md"))]
    chrome = [p for p in lacking if linkedin(p["url"]) or chrome_only(p["url"])]
    ask = [p["id"] for p in lacking if p not in chrome][:LEFT_TEXTS] if live else []
    if ask:
        try:
            run("fetch_jd.py", *ask, "--posting")
        except SystemExit as problem:
            print(f"ad texts of left-out postings: {problem}")
    read = sum(1 for i in ask if os.path.isfile(os.path.join(postings_dir(ENV), i + ".md")))
    lost = len(lacking) - len(chrome) - read
    parts = [f"{saved + read} kept"] * bool(saved + read) + [f"{len(chrome)} only Chrome reads"] * bool(chrome) \
        + [f"{lost} not read"] * bool(lost)
    return "ad texts of left-out postings: " + ", ".join(parts) if parts else ""


def note_offers(book, new, left):
    """What this run learned for the offer check (offers.note): each new posting's job numbers, team and offer, and
    the day each open or applied-to job's ad was last seen listed."""
    today, rows = today_iso(), {}
    for p in new:
        post, why = book.posts[p["id"]], left.get(p["id"], "")
        repeat = left_code(why) if left_kind(why) in OFFER_KINDS else ("", "")
        first = book.posts.get(repeat[1])
        rows[p["id"]] = {"numbers": sorted(post.numbers), "team": post.team, "first": today, "last": today,
                         "offer": (first or post).offer}
    rows.update({i: {"first": post.first, "last": today} for i, post in book.posts.items()
                 if post.row and post.last == today})
    offers.note(ENV, rows)


def cheap_rows(found, new_urls, new, backlog, left, unread=0):
    """The funnel rows of stages a, b and c (cascade.log_stage, in an open run only) and their line, from this run's
    postings: in, every posting found in the window and every carried one; dropped, each once, by its first reason
    (the row's terms and places, the title rules, seen before, then the left-out reasons by left_kind); c's waiting,
    unread: the LinkedIn remote postings with no text saved, which wait, none dropped. Example: "cascade: a 412>190 |
    b 190>120 | c 120>45 (5 wait)"."""
    titles = {p["id"]: p["title"] for p in new + backlog}
    kept = {job_id(p["url"]) for p in found}  # a posting a second row kept is no drop
    carried = {p["url"] for p in backlog}
    drops, ids = [], set()
    for stage, reason, pid, title in DROPS:
        if pid not in ids and pid not in kept:
            ids.add(pid)
            drops.append((stage, reason, pid, title))
    for p in found:
        if p["url"] not in new_urls and p["url"] not in carried and job_id(p["url"]) not in ids:
            ids.add(job_id(p["url"]))
            drops.append(("a", "seen before", job_id(p["url"]), p["title"]))
    for pid, why in left.items():
        kind = left_kind(why)
        drops.append((STAGE_OF.get(kind, "a"), kind, pid, titles.get(pid, "")))
    n_in = len(FOUND_LINKS | carried)
    rows = {}
    for stage in ("a", "b", "c"):
        mine = [(reason, pid, title) for s, reason, pid, title in drops if s == stage]
        counts, samples = cascade.tally(mine)
        waits = unread if stage == "c" else 0
        rows[stage] = cascade.stage_row(stage, n_in, counts, samples, waits=waits)
        cascade.log_stage(ENV, stage, n_in, counts, samples, waits=waits)
        n_in = rows[stage]["out"]
    return cascade.line(rows)


def main():
    """collect(), then a last line with its own seconds ("took 742 s": it runs in the background, where a long run is
    no problem); ended by one of its own exits with a text (a broken setting, a script that failed): that text is
    also a problem of the run (0.82.0)."""
    began = time.monotonic()
    try:
        collect()
    except SystemExit as stop:
        if isinstance(stop.code, str):
            note_problem(f"collect_postings.py ended: {stop.code}", "put right what it names, then run the search "
                         "step again")
        raise
    print(f"took {time.monotonic() - began:.0f} s")


def collect():
    global ENV
    args = sys.argv[1:]
    opts = {}
    for flag in ("--env", "--out", "--from", "--since", "--rows", "--linkedin"):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args):
                sys.exit(f"{flag} takes a value")
            opts[flag] = args[i + 1]
            del args[i:i + 2]
    add = "--add" in args
    listing = "--list" in args  # every posting's line, as before 0.64.0; the default prints counts
    if [a for a in args if a not in ("--add", "--list")]:
        sys.exit(cli.usage(__doc__, __file__))
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    # 0.83.0: --from (saved answers in place of every fetch) naming no folder read every source as answering nothing.
    # --linkedin's folder is made by linkedin.py plan only when it planned a page: one not there is none saved yet.
    if opts.get("--from") and not os.path.isdir(opts["--from"]):
        sys.exit(f"--from: {opts['--from']} is no folder")
    ENV = jsenv.load(opts.get("--env"), __file__)
    rows_of_log = [] if opts.get("--since") else log_rows(ENV)
    try:
        run_start = window_start(opts.get("--since"), rows_of_log)
    except ValueError:
        sys.exit("--since takes a date, YYYY-MM-DD or YYYY-MM-DDTHH:MM")
    role_terms, regions = terms(ENV.get("ROLE_TERMS")), load_places(ENV)
    rules = title_rules(ENV)
    try:
        # Stage c's own rule (0.89.0, lesson 277): a non-software engineering discipline is a no for a software
        # profile; for another profile the rule is off.
        software = cascade.software_profile(ENV)
    except SystemExit as problem:
        print(f"the engineering-discipline title rule is off this run: {problem}")
        software = False
    if vectors.gate_on(ENV):
        VECTORS[0] = vectors.judge(ENV, jobstore.open(ENV), "titles")
    # ROW_TERMS=filter: every row's terms stay its title filter (0.48.0; seen 23 Nov: rows tuned with their terms as
    # filters got 93 more fit checks a week and no more high fits when their terms only searched).
    row_terms = (ENV.get("ROW_TERMS") or "").strip().lower()
    if row_terms not in ("", "search", "filter"):
        sys.exit(f"ROW_TERMS is search or filter (empty: search): got {row_terms!r}")
    term_rules = {} if row_terms == "filter" else rules
    since_args = ["--since", opts["--since"]] if opts.get("--since") else []
    rows = [r for r in json.loads(run("searches.py", "due", "--json", *since_args) or "[]") if r.get("method") == "script"]
    # 0.97.0: under ROW_TERMS=filter a title another due row's terms (or ROLE_TERMS) cover is kept, never dropped for
    # its own row's (seen 13 Dec: "Solutions Architect" found by a "java" row was dropped, and a real fit lost).
    covered = ",".join(sorted({w for r in rows for w in terms(r.get("query"))} | set(role_terms))) \
        if row_terms == "filter" else ""
    if opts.get("--rows"):
        # A widening round reads only its own new rows, not every due row again (0.46.6; seen 21 Nov: about 160
        # rows, 30-40 minutes a round). Example: --rows 181,182.
        ids = [x.strip() for x in opts["--rows"].split(",") if x.strip()]
        if not ids or not all(x.isdecimal() for x in ids):
            sys.exit(f"--rows takes search ids, comma-separated: got {opts['--rows']!r}")
        wanted_ids = {int(x) for x in ids}  # numbers: "0181" is row 181
        not_due = sorted(wanted_ids - {int(r["id"]) for r in rows})
        rows = [r for r in rows if int(r["id"]) in wanted_ids]
        if not_due:
            print(f"--rows: not due, not read: {', '.join(map(str, not_due))} (searches.py list)")
    rows.sort(key=rank)  # boards and feeds first, then LinkedIn by city, then LinkedIn remote
    found, read, refusals, by_terms = [], [], {}, {}  # by_terms: link -> '"<title>" (row <id>)'
    against = {}  # (title rule's key, what it matched) -> [(row id, term, title)] it left out though asked for
    answered, in_part = [], {}  # the rows with an answer; source -> the ids of its searches read in part
    owed = {}  # row id -> the window's start a row left due without a read still owes (searches.py owe)

    def owe(row, start):
        if not (row.get("last_checked") or "")[:10] and not owed_start(row):
            owed[row["id"]] = start.strftime("%Y-%m-%dT%H:%M")
    # A line per source as its first search starts (0.52.0; seen 24 Nov: 17 minutes with nothing printed).
    per_source, started = {}, set()
    for row in rows:
        per_source[row["source"]] = per_source.get(row["source"], 0) + 1
    for row in rows:
        if row["source"] not in started:
            started.add(row["source"])
            n = per_source[row["source"]]
            progress(f"reading {row['source']}: {n} search{'es' if n > 1 else ''} "
                     f"({len(started)} of {len(per_source)} sources)")
        if not (terms(row.get("query")) or role_terms):
            read.append(f"search {row['id']} {row['site']}: no terms and no ROLE_TERMS: skipped; it stays due")
            continue
        if refusals.get(row["source"], 0) >= SOURCE_REFUSALS:
            read.append(f"search {row['id']} {row['site']}: {row['source']} is held ({SOURCE_REFUSALS} refusals in a "
                        "row); it waits for the person's fix or skip")
            continue
        last = row.get("last_checked") or ""
        start = row_start(row, run_start, bool(opts.get("--since")))
        try:
            texts = answers(row, opts.get("--from"), start, terms(row.get("query")) or role_terms,
                            opts.get("--linkedin"))
        except Refused as problem:
            gone = False
            if problem.code == 404:
                said = run("searches.py", "fail", str(row["id"]), "404").strip()
                print(said)
                gone = " gone since " in said  # no longer due: "it stays due" would be false (30 Nov 2026)
            if problem.code == 429:
                refused(row, refusals)
            read.append(f"search {row['id']} {row['site']}: not read ({problem})" + ("" if gone else "; it stays due"))
            owe(row, start)
            continue
        except (OSError, ValueError) as problem:
            read.append(f"search {row['id']} {row['site']}: not read ({problem}); it stays due")
            owe(row, start)
            continue
        answered.append(row)  # a row with an answer: its titles with no page are counted (no_page_titles)
        part = PARTIAL.get(row.get("id"))
        if isinstance(part, Refused) and part.code == 429:
            refused(row, refusals)  # its last page refused: the source still refuses
        else:
            refusals[row["source"]] = 0  # an answer ends a run of refusals
        try:
            # An answer that is no source's JSON (a maintenance page, another shape) costs its own row, never the run.
            page_terms = PAGE_TERMS.get(row.get("id")) or []
            postings = [(p, page_terms[n] if n < len(page_terms) else "") for n, text in enumerate(texts)
                        for p in parse(row["source"], row.get("board", ""), text)]
        except (ValueError, AttributeError, TypeError, KeyError) as problem:
            read.append(f"search {row['id']} {row['site']}: not read (not the source's JSON: "
                        f"{type(problem).__name__}); it stays due")
            BOARD_LEFT.clear()
            owe(row, start)
            continue
        for posting, why in BOARD_LEFT:
            drop(row, "board's fields", posting, why)
        BOARD_LEFT.clear()
        # A board lists only open postings: its first read takes them all, so the posting that led to the board is
        # never lost to the window (0.46.0); from the second on, one from before the last read is "late" (below).
        # One day of margin: a posting's date is its source's day (UTC, US offsets), the last read the local time
        # (30 Nov 2026: a night read lost what was published between local midnight and it). seen drops the known.
        since = "" if row["source"] in BOARDS and not last[:10] else \
            (start - datetime.timedelta(days=1)).date().isoformat()
        # 0.103.0: an older posting of the same answer is looked at again under today's places, terms and title rules,
        # so one that a wider scope takes now is found (before, it stayed behind the window for good): a board's
        # whole, another source's LOOK_BACK days. It counts only when it is new and passes: no drop row, no line.
        # LinkedIn's answer holds its window alone (the docstring says how to read it again by hand).
        oldest = since if row["source"] == "linkedin" else "" if row["source"] in BOARDS else \
            min(since, (datetime.date.today() - datetime.timedelta(days=LOOK_BACK)).isoformat())
        kept, dropped = [], {}
        for (t, c, p, d, u), page_term in postings:
            t, c, p, u = (str(x or "") for x in (t, c, p, u))  # a null title or place ("name": null) is ""
            if u:
                LISTED.add(link_key(u))
            if not u or (d and oldest and d < oldest):
                continue
            late = bool(d and since and d < since)
            if not late:
                FOUND_LINKS.add(u)  # stage a's in: every posting found in the window (0.89.0)
            # Every place the board names (PLACES_OF): the first one that passes is the posting's place. A LinkedIn
            # page of the row's own geoId: the place name it shows counts as the row's (geo_place).
            place = next((x for x in [p] + PLACES_OF.get(u, [])
                          if wanted(row, t, geo_place(row, x), role_terms, regions, term_rules)
                          or u in READER_FIT and wanted(dict(row, query=t), t, geo_place(row, x), role_terms, regions)
                          or covered and wanted(dict(row, query=covered), t, geo_place(row, x), role_terms, regions,
                                                term_rules)), None)
            if place is None and late:
                continue
            if place is None:
                # Counted (0.89.0): a title without the row's terms is stage c's, a place outside the row's stage b's.
                reason = "outside the row's places" if title_wanted(row, t, role_terms, term_rules) or covered \
                    and title_has(t, terms(covered)) else "row's terms"
                DROPS.append((STAGE_OF[reason], reason, job_id(u), t))
                drop(row, reason, (t, employer_of(row, c), p, d, u))
                # A posting saved from Chrome under a row whose terms its title lacks, and whose place passes (the
                # same row with the title as its terms takes it): named with its title and row (0.82.0; four were
                # dropped with no line, and added again by hand).
                if row["source"] == "linkedin" and not title_has(t, terms(row.get("query")) or role_terms) \
                        and any(wanted(dict(row, query=t), t, geo_place(row, x), role_terms, regions, term_rules)
                                for x in [p] + PLACES_OF.get(u, [])):
                    by_terms.setdefault(u, f'"{t}" (row {row["id"]})')
                continue
            # Before any text is read: the person's title rules, then the plugin's discipline rule (stage c).
            why = "" if u in READER_FIT else title_stop(t, rules, software, job_id(u), log=not late)
            if why and late:
                continue
            if why:
                dropped[why] = dropped.get(why, 0) + 1
                DROPS.append(("c", "title rule", job_id(u), t))
                drop(row, "title rule", (t, employer_of(row, c), p, d, u), why,
                     "" if why == NEAR_LEFT else title_word(t, rules))
                clash = why != NEAR_LEFT and rule_against(t, terms(row.get("query")) or role_terms, rules)
                if clash:
                    against.setdefault(clash[1:], []).append((row["id"], clash[0], t))
            else:
                if late:
                    LATE.add(u)
                # The term that found it (0.89.0): its page's, else the row's term its title holds.
                kept.append((t, c, place, d, u, page_term or cascade.term_of(t, terms(row.get("query")) or role_terms)))
        if dropped:
            TITLE_LEFT[0] += sum(dropped.values())
            read.append(("title rules", f"search {row['id']} {row['site']}: title rules left out "
                         + ", ".join(f"{n} ({why})" for why, n in sorted(dropped.items()))))
        by = found_by(row)
        # A board's postings carry the employer's name as the search row names it, never the board's slug.
        found += [dict(title=t, company=employer_of(row, c), location=p, date=d, url=u, found_by=by, search=row["id"],
                       rank=rank(row), gate=remote_gate(row, p), found_term=term,
                       **({"answers": {"date": datetime.date.today().isoformat(), "reader_fit": True}}
                          if u in READER_FIT else {}))
                  for t, c, p, d, u, term in kept]
        if part is not None:
            read.append(f"search {row['id']} {row['site']}: read in part ({part}); it stays due")
            in_part.setdefault(row["source"], []).append(row["id"])  # one row a source, after every row (0.88.0)
            owe(row, start)
            continue
        read.append((row, [u for _, _, _, _, u, _ in kept], by))
    for source, ids in in_part.items():
        note_problem(f"read in part: {len(ids)} search{'es' if len(ids) > 1 else ''} of {source} ({joined(ids)}); "
                     f"{'each stays' if len(ids) > 1 else 'it stays'} due", "nothing now: the next run reads "
                     f"{'each' if len(ids) > 1 else 'it'} again from its own last read", key=f"search: in part {source}")
    no_page_titles(answered)
    if by_terms:
        n = len(by_terms)
        said = (f"saved LinkedIn pages: {n} posting{'s' if n > 1 else ''} left out by {'their' if n > 1 else 'its'} "
                f"row's terms: {', '.join(by_terms.values())}")
        print(said)
        note_problem(said, "save each under a row whose terms its title holds")
    for said in against_lines(against):
        print(said)
        note_problem(said, "the person decides: change the title rule (searches.py rules lists them), or remove the "
                     "term (searches.py terms <id> remove)", key="search: " + said.split(" leaves out ")[0])
    # 0.109.0: a link of another scheme than http or https (file:///C:/...) from a feed or a saved page is never
    # tracked: track.py add refuses it, which would end this run.
    other = sorted({web.scheme(p["url"]) for p in found if web.not_kept("url", p["url"])})
    if other:
        said = (f"left out: {sum(1 for p in found if web.not_kept('url', p['url']))} posting(s) whose link is no web "
                f"link ({', '.join(s + ':' for s in other)}): only http and https are tracked")
        found = [p for p in found if not web.not_kept("url", p["url"])]
        print(said)
        note_problem(said, "nothing: a feed or a saved page gave a link of another scheme")
    links = os.path.join(jobstore.records_dir(ENV), f".collect-links.{os.getpid()}.txt")  # a run's own (0.101.0)
    with open(links, "w", encoding="utf-8") as fh:
        fh.write("\n".join(p["url"] for p in found))
    try:
        new_urls = {line.split(" ", 1)[1] for line in run("searches.py", "seen", "--file", links).splitlines()
                    if line.startswith("new ")} if found else set()
    finally:
        os.remove(links)
    LATE.difference_update(FOUND_LINKS)  # in another row's window
    found = [p for p in found if p["url"] not in LATE or p["url"] in new_urls]  # an older posting known already
    FOUND_LINKS.update(LATE & new_urls)
    seen, new = set(), []
    taken = {str(j.get("id")) for j in jobstore.open(ENV).jobs("all") if j.get("id")} if new_urls else set()
    for p in sorted(found, key=lambda p: p["rank"]):  # of one job found twice, the board's or feed's link is kept
        if p["url"] in new_urls and p["url"] not in seen:
            seen.add(p["url"])
            p["id"] = new_job_id(p["url"], taken)
            new.append(p)
    for p in new if listing else []:
        print(" | ".join((p["company"], p["title"], p["location"], p["date"] or "-", p["url"], p["found_by"])))
    left = {}  # posting id -> why it is left out of the funnel; recorded "skipped" with --add
    # Every offer check (0.102.0, offers.py) reads the records and this run's postings from one index.
    book = offers.Offers(ENV) if new or opts.get("--out") else None
    if book:
        book.listed(LISTED, today_iso())
    for p in new:
        numbers, team = NUMBERS.get(p["url"], ([], ""))
        book.add(offers.Post(p["id"], p["company"], p["title"], p["location"], [p["url"]], text=TEXTS.get(p["url"], ""),
                             held={"numbers": numbers, "team": team, "first": today_iso(), "last": today_iso()}))
    if opts.get("--out"):
        raw = (ENV.get("MAX_NEW_PER_RUN") or "30").strip().lower()
        if raw != "unlimited" and not raw.isdecimal():
            sys.exit(f"MAX_NEW_PER_RUN is a number or unlimited: got {raw!r}")
        # 0.89.0: the run's limit is the full fit check's (workflow_args.py fitLimit): every posting that passes the
        # cheap stages a, b and c goes into the search file, for the model stages.
        rows_by_id = {r["id"]: r for r in saved_rows(ENV)}
        held = jobstore.open(ENV)  # a summary row's prep is in its detail or prep file (0.74.0: held_prep)
        backlog = [dict(id=j["id"], title=j.get("title", ""), company=j.get("company", ""), url=j.get("url", ""),
                        location=j.get("location", ""), date=j.get("date", ""), found_by=j.get("found_by", ""),
                        search=j.get("search", ""), unread=j.get("unread", ""), found_term=j.get("found_term", ""),
                        ends=j.get("ends", ""), answers=stored_answers(j))
                   for j in held.jobs() if j.get("id")  # a row with no id is no backlog job (0.81.1)
                   # Any finder (0.47.0; before, only "script:" ones: a job added by track.py add --file or
                   # by hand reached no run). track.py reopen: from its "reopened" day on (--per-day paces
                   # them); the field stays on the row, so a reopened job left found and unprepared comes back
                   if j.get("status") == "found"
                   and (not j.get("reopened") or str(j["reopened"]) <= datetime.date.today().isoformat())
                   and not held.held_prep(j, True) and j["id"] not in {p["id"] for p in new}]
        for p in backlog:
            row = rows_by_id.get(int(p["search"])) if str(p["search"]).isdecimal() else None
            p["rank"] = rank(row) if row else (2 if p["found_by"].startswith("script:linkedin") else 0)
            p["gate"] = bool(row and remote_gate(row, p.get("location", "")))
            # A remote search's posting passes the row's places as when it was new (wanted); its text decides.
            p["places"] = terms(row.get("place")) or PLACES if row and row.get("mode") == "remote" else None
            # A link the person sent (0.89.0): no stage but a (an excluded employer), no offer check,
            # no employer limit: straight to the full fit check.
            p["person"] = p["found_by"] == cascade.PERSON
        all_backlog = list(backlog)  # the funnel rows' in counts every carried posting
        for p in new:
            p["wanted"] = True  # its labels passed its row's places (wanted): stage b reads its text only
        postings = postings_dir(ENV)
        cheap = lambda: [p for p in new + backlog if p["id"] not in left and not p.get("person")]  # noqa: E731
        # Stage a (0.89.0): an employer the records exclude, before the run's limit; read only, as employer.py check
        # reads it (employerlib.check_view): employer.py check --file --record goes on for the rest.
        # The person's own link too: an excluded employer keeps it out, with its line in the run's report.
        sent = [p for p in new + backlog if p.get("person") and p["id"] not in left]
        excluded = excluded_employers(cheap() + sent)
        for p in sent:
            if p["id"] in excluded:
                print(f"your link stays out: {p['id']} | {p['company']} | {p['title']} | {excluded[p['id']]}")
        left.update(excluded)
        # Stage b (0.89.0, lesson 274): every posting's place, whoever found it: its own text when saved, then its
        # labels (place_verdict). A script's label outside the places is out (seen: 19 of 263 carried postings); a
        # lead from another finder with no remote stated and a city outside them is out too (before, a lead went to
        # the fit check on any label); the 0.52.0 case stays in: a lead labelled "Remote, <country>" whose text says
        # remote work in a region the person accepts. Unclear: the model stage reads it.
        for p in cheap():
            verdict, why = place_verdict(p, saved_text(p, postings), regions)
            if verdict == "out":
                left[p["id"]] = why
            elif verdict == "unclear":
                p["place"] = "unclear"
        # Stage c (0.89.0): a carried posting gets the title rules too (a new one had them before its text was read).
        carried = {p["id"] for p in backlog}
        for p in [p for p in cheap() if p["id"] in carried and not (p.get("answers") or {}).get("reader_fit")]:
            why = title_stop(p["title"], rules, software, p["id"])
            if why:
                left[p["id"]] = "title rule: " + why
        if VECTORS[0]:
            VECTORS[0].close(write=add)
        try:
            fit = choices.fit_settings(ENV)
            left.update(language_left(cheap(), fit))
        except SystemExit as problem:  # a broken fit settings file stops this filter only, never the search
            print(f"the other-language filter is off this run: {problem}")
        # The offer check, after the place and the title (0.102.0: before them, an ad for a place outside the person's
        # blocked the same role in a place they take): only an offer proven the same as one applied to, declined,
        # skipped for fit or already in the records is left out; the person's own link never is.
        out = {i for i in left if i in carried}  # a carried posting this run leaves out blocks nothing
        for p in cheap():
            why = book.repeat_of(book.posts[p["id"]], carried=p["id"] in carried, skip=out)
            if why:
                left[p["id"]] = why
                if why.startswith("repost of "):  # named in the run's report, whatever --list says
                    print(f"applied to before: {p['id']} | {p['company']} | {p['title']} | {why}")
        # An employer's own application limit, once its sent jobs reach it (employer.py limit; 0.51.0). flat_jobs of
        # the store's tracker is st.jobs(); a 0.51.0 check reads this line.
        reached = el.at_limit(ENV, flat_jobs(jobstore.open(ENV).tracker(scope="all"))) if ENV.get("EMPLOYER_CHECKS") \
            else {}
        if reached:
            left.update({p["id"]: el.limit_hit(p["company"], reached) for p in new + backlog
                         if p["id"] not in left and not p.get("person") and el.limit_hit(p["company"], reached)})
        for p in new + backlog if listing else []:
            if p["id"] in left:
                print(f"left out: {p['id']} | {p['company']} | {p['title']} | {left[p['id']]}")
        fresh = [p for p in new if p["id"] not in left]
        backlog = [p for p in backlog if p["id"] not in left]
        # Filled in the sources' order (boards and feeds, LinkedIn by city, LinkedIn remote), newest first within
        # each; a LinkedIn remote posting goes in only when its own text speaks of remote work.
        order = sorted(fresh, key=lambda p: p["date"] or "", reverse=True) + \
            sorted(backlog, key=lambda p: p["date"] or "", reverse=True)
        order.sort(key=lambda p: p["rank"])
        checks_raw = (ENV.get("LOCATION_CHECKS") or str(LOCATION_CHECKS)).strip()
        if not checks_raw.isdecimal():
            sys.exit(f"LOCATION_CHECKS is a number: got {checks_raw!r}")
        checks = int(checks_raw)
        chosen, unread = [], 0
        for p in order:
            if p.get("person"):
                chosen.append(p)  # the person's own link: no place check
                continue
            if p.get("gate"):
                # Its text from Chrome: this run's page (TEXTS), else a text file saved before.
                text_file = os.path.join(postings, p["id"] + ".md")
                text = TEXTS.get(p["url"], "")
                if not text and os.path.isfile(text_file):
                    with open(text_file, encoding="utf-8-sig") as fh:
                        text = fh.read()
                if not text:
                    print(f"no text saved for {p['id']} ({p['url']}): save it from Chrome as "
                          f"{text_file.replace(os.sep, '/')} (references/sites/linkedin-search.md); it waits")
                    unread += 1
                    continue
                if not REMOTE_WORDS.search(html.unescape(re.sub(r"<[^>]+>", " ", text))):
                    left[p["id"]] = "location: its text says nothing of remote work (LinkedIn remote search)"
                    if listing:
                        print(f"left out: {p['id']} | {p['company']} | {p['title']} | {left[p['id']]}")
                    continue
            elif checks > 0 and not p["found_by"].startswith("script:linkedin"):
                checks -= 1  # the posting's own page, before any token is spent on it (19 Nov: 32 of 40 out)
                why = location_out(p, opts.get("--from"), regions)
                if why:
                    left[p["id"]] = why
                    if listing:
                        print(f"left out: {p['id']} | {p['company']} | {p['title']} | {why}")
                    continue
            chosen.append(p)
        # The same offer found twice: one fit check, not two. After every place check, so the one that stays passed.
        kept, twins = set(), []
        for p in chosen:
            twin = "" if p.get("person") else book.twin_of(book.posts[p["id"]], kept)
            if twin:
                left[p["id"]] = f"the same job as {twin} (found twice this run)"
                twins.append(p["id"])
                if listing:
                    print(f"left out: {p['id']} | {p['company']} | {p['title']} | {left[p['id']]}")
            else:
                kept.add(p["id"])
        chosen = [p for p in chosen if p["id"] not in twins]
        if unread:
            print(f"{unread} LinkedIn remote postings wait for the next run: no text saved from Chrome")
        companies = {}
        pays = pay_table(ENV)[1]
        # A posting the last fit check could not read: its text is saved now (fetch_jd.py --posting) for this one.
        unread_ids = [p["id"] for p in chosen if p.get("unread")]
        formed = set()  # the postings whose form was read in this run: only these pass a questions_file
        if unread_ids and not opts.get("--from"):
            fetched = run("fetch_jd.py", *unread_ids, "--posting").strip()
            print(fetched)
            formed |= formed_ids(fetched)
        # A board's list carried the posting text (TEXTS): saved now, so the fit check reads it whole, with no fetch
        # and no "check in browser" (0.46.0).
        saved = 0
        for p in chosen:
            text_file = os.path.join(postings, p["id"] + ".md")
            # Never over a file that exists (a text read in Chrome, a shorter one saved earlier: it stays).
            if p["url"] in TEXTS and not os.path.isfile(text_file):
                os.makedirs(postings, exist_ok=True)
                save_text(text_file, p, TEXTS[p["url"]])
                saved += 1
        if saved:
            print(f"{saved} posting texts saved for the fit check (boards' lists, LinkedIn pages from Chrome)")
        # A Greenhouse posting's form, read with its own page in this run (FORMS), beside its saved text (0.62.0):
        # the fit check copies it and fetches no API. A file of an earlier run is never passed: its "open" is old.
        forms = 0
        for p in chosen:
            if p["url"] in FORMS and os.path.isfile(os.path.join(postings, p["id"] + ".md")):
                save_form(postings, p["id"], FORMS[p["url"]])
                formed.add(p["id"])
                forms += 1
        if forms:
            print(f"{forms} posting forms saved for the fit check (Greenhouse)")
        for p in chosen:
            # A page drawn by script (seen: jobs.dover.com) gives no text to a script or to the fit check.
            text_file = os.path.join(postings, p["id"] + ".md")
            if p.get("unread") and not os.path.isfile(text_file):
                print(f"no text saved for unread {p['id']} ({p['url']}): save it from Chrome as "
                      f"{text_file.replace(os.sep, '/')} (references/sites/dover.md)")
        for p in chosen:
            p["pay"] = pay_for(pays, p["location"])
            text_file = os.path.join(postings, p["id"] + ".md")
            form_file = os.path.join(postings, p["id"] + ".questions.json")
            discovery = (p["found_by"].split(":") + [""])[1] in DISCOVERY_ONLY
            p["ends"] = p.get("ends") or ENDS.get(p["url"]) or cascade.text_ends(saved_text(p, postings)) or ""
            # 0.89.0: the term that found it, its end date, b's unclear place (the model stage reads it) and the
            # person's own link (no cheap stage) and the stages' stored answers, each only when there is one.
            companies.setdefault(p["company"], []).append({k: p[k] for k in ("id", "title", "url", "location", "date", "found_by")}
                                                          | {k: p[k] for k in ("found_term", "ends", "place", "person",
                                                                                "answers") if p.get(k)}
                                                          | ({"pay": p["pay"]} if p["pay"] else {})
                                                          | ({"text_file": text_file.replace(os.sep, "/")}
                                                             if os.path.isfile(text_file) else {})
                                                          | ({"questions_file": form_file.replace(os.sep, "/")}
                                                             if p["id"] in formed and os.path.isfile(form_file)
                                                             else {})
                                                          | ({"apply_url": "", "apply_note": "apply on the employer's "
                                                              "own careers page (this site's posting pages are blocked)"}
                                                             if discovery else {"apply_url": p["url"]}))
        # "cascade": true (0.89.0): the file of a collector that ran the cheap stages; workflow_args.py passes its
        # postings to the model stages, and the full check takes at most MAX_NEW_PER_RUN of them.
        recordlib.write_file(opts["--out"], json.dumps({"cascade": True, "companies": [{"name": n, "jobs": j} for n, j
                                                                                     in companies.items()]},
                                                      ensure_ascii=False, indent=1))
        # In the tracker, a posting the full check does not take waits for the next run; without --add a new one is
        # not there: past the limit, it is lost (named by its count: the model stages decide which ones).
        past = max(0, len(chosen) - int(raw)) if raw != "unlimited" else 0
        new_ids = {p["id"] for p in new}
        lost = 0 if add else min(past, sum(1 for p in chosen if p["id"] in new_ids))
        print(f"{len(chosen)} postings for this run's fit stages; the full check takes at most MAX_NEW_PER_RUN={raw} "
              "of them, the rest wait for the next run" + (f"; up to {lost} new past it are not kept (not in the "
                                                            "tracker without --add)" if lost else ""))
        said = cheap_rows(found, new_urls, new, all_backlog, left, unread)
        if said:
            print(said)
    elif new:  # no places are read without --out: the twins alone
        kept = set()
        for p in new:
            twin = book.twin_of(book.posts[p["id"]], kept)
            if twin:
                left[p["id"]] = f"the same job as {twin} (found twice this run)"
            else:
                kept.add(p["id"])
    if add:
        for p in new:
            ends = p.get("ends") or ENDS.get(p["url"]) or cascade.text_ends(TEXTS.get(p["url"], "")) or ""
            run("track.py", "add", p["id"], p["company"], p["title"], p["url"], f"found_by={p['found_by']}",
                f"search={p['search']}",
                *([f"location={p['location']}"] if p["location"] else []),
                *([f"date={p['date']}"] if p["date"] else []),
                *([f"found_term={p['found_term']}"] if p.get("found_term") else []),
                *([f"ends={ends}"] if ends else []))
    if add and left:
        # One tracker write for every posting left out: it is in the tracker, so it is never "new" again. Each is
        # skipped with the reason code of its sentence (left_code, 0.67.0) beside it.
        batch = os.path.join(jobstore.records_dir(ENV), f".collect-left.{os.getpid()}.tsv")  # a run's own
        with open(batch, "w", encoding="utf-8", newline="\n") as fh:
            # The sentence is this script's own: shortened to the note's cap (0.68.0), its code from the whole.
            fh.write("".join(f"{k}\t{chr(9).join(left_code(v))}\t{shorten(v, CAPS['note'])}\n"
                             for k, v in left.items()))
        try:
            said = run("track.py", "end", "--file", batch, none_written_ok=True)
            # A line track.py left out is said, never lost unsaid (0.67.0). Example: "end --file: line 2, P1, not
            # changed: the id is on 2 rows".
            for line in said.splitlines():
                if ", not changed: " in line:
                    print(line)
        finally:
            os.remove(batch)
    if add and book:  # last: a fault here leaves no repeat recorded as found
        note_offers(book, new, left)
    if add:
        log_drops(found)
    # A row left due without a read keeps the window's start it owes, so a later run's window does not skip it.
    for rid, owed_from in owed.items():
        run("searches.py", "owe", str(rid), owed_from)
    # Marked read only now: a search whose postings failed to be written stays due, so none is lost to its date.
    sources = {}
    for item in read:
        if isinstance(item, str):
            print(item)
            continue
        if item[0] == "title rules":  # counted in the left-out line; the search's own line with --list
            if listing:
                print(item[1])
            continue
        row, n, by = item
        new_here = sum(1 for p in new if p['search'] == row['id'])
        run("searches.py", "done", str(row["id"]), f"found={new_here}")
        searched, got = sources.get(row["source"], (0, 0))
        sources[row["source"]] = (searched + 1, got + new_here)
        if listing:
            n = sum(1 for u in n if u not in LATE or u in new_urls)
            print(f"search {row['id']} {row['site']}: {n} matching, read")
    if sources:
        print("by source: " + "; ".join(f"{k} {a} search{'es' if a != 1 else ''} read, {b} new"
                                        for k, (a, b) in sources.items()))
    out_counts = left_counts(left, TITLE_LEFT[0], len({p["url"] for p in found} - new_urls))
    if sum(out_counts.values()):
        print(f"left out {sum(out_counts.values())}: " + ", ".join(f"{n} {k}" for k, n in out_counts.items() if n)
              + ("" if listing else " (--list: every posting's line)"))
    if LANGUAGE_LEFT:
        print("Remote Rocketship postings left out for a required language the records do not list: "
              + ", ".join(f"{k} {v}" for k, v in sorted(LANGUAGE_LEFT.items())))
    if add:  # after every record of the run: pages are read here
        said = left_texts(new, left, live=not opts.get("--from"))
        if said:
            print(said)
    searches_read = sum(1 for x in read if isinstance(x, tuple) and len(x) == 3)
    print(f"{len(new)} new postings from {searches_read} searches read by script"
          + (", added to the tracker" if add and new else "") + f"; window from {run_start:%Y-%m-%d %H:%M}")


if __name__ == "__main__":
    main()
