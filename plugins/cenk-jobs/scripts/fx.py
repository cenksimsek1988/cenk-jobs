"""A pay figure as it is typed into a form: in another currency at the European Central Bank's reference rate of the
day, rounded up, and in every case rounded up until its significant part ends in 0 or 5 (paylib.py).

    fx.py <amount> <from> <to> --per year|month|day|hour [--on <YYYY-MM>] [--step 100] [--rates <file>]

Prints one line, which the answer record keeps as the answer's note; the figure after "typed:" is the one the form
gets. Examples:
    fx.py 60000 EUR USD --per year  ->  60000 EUR a year = 64872 USD; typed: 65000 USD (ECB 1.0812, 2026-11-19)
    fx.py 87920 USD USD --per year  ->  87920 USD a year; typed: 90000 USD
The same currency twice needs no rate and no network. The rates are the ECB's daily reference rates against the euro
(eurofxref-daily.xml); a pair without the euro goes through it. --rates <file>: that XML saved before (tests, or no
network). A currency the ECB does not list exits 1.
--on <YYYY-MM> (0.99.0): the rate of that month's last day the ECB's history lists (eurofxref-hist.xml, or --rates
in its shape), for a past salary: a TRY salary loses value fast. A month it does not list: exit 1. --step 100
(Cenk, 15 Dec 2026): the typed figure rounded up to a multiple of 100 instead of paylib's rule, for a last salary.
Example (a made-up rate of 48.6 TRY a euro): fx.py 150000 TRY EUR --per month --on 2026-09 --step 100 -> 150000 TRY
a month = 3087 EUR; typed: 3100 EUR (ECB 0.0206, 2026-09-30)
The amount is typed for a form, so only a form with one reading is taken (paylib.py reads a posting's own pay text,
by its own rule): digits alone (60000); a decimal part of one or two digits after "." or ","
(62.5, 62,50); thousands marks in two groups or more, or with a decimal part after them (1.234.567, 1,234.56,
60.000,00). One mark followed by exactly three digits (60.000, 1,234, 0.125) can be thousands or decimals: refused,
exit 2; write it without a thousands mark. Any other text: the usage line, exit 1.
"""
import math
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paylib  # noqa: E402
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

ECB = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
ECB_HISTORY = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.xml"  # every day since 1999, the same shape


def rates_in(xml_text, month):
    """({currency: units per euro}, date) of the month's last day an ECB history XML lists; ({}, "") when it lists
    none. Example: month "2026-09" -> the rates of 2026-09-30, EUR 1."""
    root = ET.fromstring(xml_text)
    best, day = None, ""
    for el in root.iter():
        when = el.get("time") if el.tag.endswith("Cube") else None
        if when and when[:7] == month and when > day:
            best, day = el, when
    if best is None:
        return {}, ""
    rates = {"EUR": 1.0}
    for el in best:
        if el.get("currency") and el.get("rate"):
            rates[el.get("currency").upper()] = float(el.get("rate"))
    return rates, day


def rates_from(xml_text):
    """({currency: units per euro}, date) from the ECB's daily XML; EUR is 1."""
    root = ET.fromstring(xml_text)
    rates, day = {"EUR": 1.0}, ""
    for el in root.iter():
        if el.tag.endswith("Cube") and el.get("time"):
            day = el.get("time")
        if el.tag.endswith("Cube") and el.get("currency") and el.get("rate"):
            rates[el.get("currency").upper()] = float(el.get("rate"))
    return rates, day


def option(args, name):
    """The value after name, removed from args; "" when name is not there."""
    if name not in args:
        return ""
    i = args.index(name)
    if i + 1 >= len(args):
        sys.exit(cli.usage(__doc__, __file__))
    value = args[i + 1]
    del args[i:i + 2]
    return value


def amount_of(text):
    """The amount, from a form with one reading only (see the module doc); "two" for one mark and three digits, which
    reads as thousands or as decimals; None for any other text. Example: "1,234.56" -> 1234.56."""
    # [0-9], not \d: an Arabic-Indic or full-width digit is no amount a form takes.
    if re.fullmatch(r"[0-9]+", text):
        return float(text)
    if re.fullmatch(r"[0-9]+[.,][0-9]{1,2}", text):
        return float(text.replace(",", "."))
    if re.fullmatch(r"[0-9]+[.,][0-9]{3}", text):
        return "two"
    found = re.fullmatch(r"([0-9]{1,3})((?:([.,])[0-9]{3})+)(?:([.,])([0-9]{1,2}))?", text)
    if not found or (found.group(4) is None and found.group(2).count(found.group(3)) < 2) \
            or found.group(4) == found.group(3) or len(set(re.findall(r"[.,]", found.group(2)))) != 1:
        return None
    whole = found.group(1) + re.sub(r"[.,]", "", found.group(2))
    return float(whole + "." + found.group(5)) if found.group(4) else float(whole)


def main():
    for stream in (sys.stdout, sys.stderr):  # a cp1252 console: "?" for a sign it lacks, never a fault
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    args = sys.argv[1:]
    path, per = option(args, "--rates"), option(args, "--per").lower()
    month, step = option(args, "--on"), option(args, "--step")
    if month and not re.fullmatch(r"20[0-9]{2}-(0[1-9]|1[0-2])", month):
        sys.exit(f"--on takes a month, YYYY-MM: got {month!r}")
    if step and step != "100":
        sys.exit(f"--step takes 100: got {step!r}")

    def typed(figure, currency):
        return math.ceil(figure / 100) * 100 if step else paylib.typed(figure, currency, per)
    # The workflow hands over a JSON number; a posting's own text may come too. Only a form with one reading is read.
    amount = amount_of(args[0]) if len(args) == 3 else None
    if amount == "two":
        print(f"fx: {args[0]} can be {int(args[0].replace('.', '').replace(',', ''))} or "
              f"{float(args[0].replace(',', '.')):g}: write it without a thousands mark", file=sys.stderr)
        sys.exit(2)
    if amount is None:
        sys.exit(cli.usage(__doc__, __file__))
    if per not in paylib.PERIODS:
        sys.exit(f"--per {'|'.join(paylib.PERIODS)}: the typed figure's rounding depends on it (0.46.5)\n" + __doc__)
    src, dst = args[1].upper(), args[2].upper()
    if src == dst:
        print(f"{args[0]} {src} a {per}; typed: {typed(amount, dst)} {dst}")
        return
    try:
        if path:
            with open(path, encoding="utf-8-sig") as fh:
                text = fh.read()
        else:
            req = urllib.request.Request(ECB_HISTORY if month else ECB, headers={"User-Agent": "cenk-jobs fx"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                text = resp.read().decode("utf-8")
        rates, day = rates_in(text, month) if month else rates_from(text)
    except (OSError, ET.ParseError, ValueError) as e:  # URLError and TLS failures are OSErrors; a sign-in page no XML
        print(f"fx: ECB rates not read from {path or (ECB_HISTORY if month else ECB)}: {type(e).__name__}: {e} -> "
              "save it with curl, then pass --rates <file>", file=sys.stderr)
        sys.exit(2)
    if month and not day:
        print(f"fx: no ECB rate in {month}: run it without --on for today's rate, and say so", file=sys.stderr)
        sys.exit(1)
    missing = [c for c in (src, dst) if c not in rates]
    if missing:
        print(f"no ECB rate for {', '.join(missing)} on {day or 'that day'}", file=sys.stderr)
        sys.exit(1)
    rate = rates[dst] / rates[src]
    # Rounded to 4 places before rounding up: 64872 / 1.0812 is 60000.000000001 in floating point, not 60001.
    converted = math.ceil(round(amount * rate, 4))
    print(f"{args[0]} {src} a {per} = {converted} {dst}; typed: {typed(converted, dst)} {dst} "
          f"(ECB {rate:.4f}, {day})")


if __name__ == "__main__":
    main()
