"""The pay figure a form gets: rounded up to a 0 or a 5, in another currency at the European Central Bank's rate.

    fx.py <amount> <from> <to> --per year|month|day|hour [--on YYYY-MM] [--step 100] [--rates <file>]

It prints one line; the figure after "typed:" goes into the form. Examples:
    60000 EUR USD --per year  ->  60000 EUR a year = 64872 USD; typed: 65000 USD (ECB 1.0812, 2026-11-19)
    87920 USD USD --per year  ->  87920 USD a year; typed: 90000 USD
The same currency twice opens no page. --on: the rate of that month's last day, for a past salary. --step 100: rounded
up to a hundred instead, for a last salary. --rates: the bank's XML from a file. An amount that reads two ways
("60.000") is refused with exit 2: write it without a thousands mark.

Rounded up means: the figure in the unit people count that currency in (thousands a year, hundreds a month, tens a
day), up to the next one that ends in 0 or 5. 87,920 USD a year is 88 thousand, so 90,000.
"""

import argparse
import math
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import web  # noqa: E402

ECB = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-{}.xml"  # daily, or hist: every day since 1999
UNIT = {"year": 1000, "month": 100, "day": 10, "hour": 1}
PERIODS = tuple(UNIT)
COUNTED_IN = {  # a currency people count in another unit. Example: "220 bin" a month in TRY is thousands
    "TRY": {"month": 1000},
    "JPY": {"year": 10000, "month": 10000},
    "KRW": {"year": 1000000, "month": 10000},
    "INR": {"year": 100000, "month": 1000},
    **{currency: {"month": 1000} for currency in ("HUF", "CZK", "SEK", "NOK", "DKK", "RUB")},
}


def typed(amount, currency, per):
    """The figure to type. Example: typed(87920, "USD", "year") is 90000."""
    unit = COUNTED_IN.get(str(currency).upper(), {}).get(per, UNIT[per])
    counted = math.ceil(round(float(amount) / unit, 6))  # 6700 / 100 is a hair over 67 in floating point
    return math.ceil(counted / 5) * 5 * unit


# --- a pay figure as a text writes it ---

_AMOUNT = re.compile(r"(?<![A-Za-z0-9.,])(\d[\d.,]*)(\s?[kK](?![A-Za-z]))?(?![0-9])")
_CURRENCY = re.compile(r"(?<![A-Za-z])[A-Z]{3}(?![A-Za-z])")
_SIGNS = {"€": "EUR", "£": "GBP"}  # a dollar sign names no one currency
_PERIOD = {
    "year": r"year|yearly|annual|annually|annum|yr",
    "month": r"month|monthly",
    "day": r"day|daily",
    "hour": r"hour|hourly|hr",
}


def _number(text):
    """Example: "75000", "75,000" and "75.000" are 75000, "62.50" is 62.5; None for a text with no one reading."""
    text = text.rstrip(".,")
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", text):  # an ad's groups of three are thousands
        return float(re.sub(r"[.,]", "", text))
    return float(text.replace(",", ".")) if re.fullmatch(r"\d+(?:[.,]\d{1,2})?", text) else None


def figure(text):
    """(amount, currency, period) of a text that holds exactly one of each, else None: nothing is guessed.
    Example: "75000 EUR gross a year" is (75000.0, "EUR", "year"); "70-80k EUR a year" is None."""
    text = str(text or "")
    amounts = _AMOUNT.findall(text)
    currencies = set(_CURRENCY.findall(text)) | {code for sign, code in _SIGNS.items() if sign in text}
    periods = [per for per, words in _PERIOD.items() if re.search(rf"(?i)(?<![A-Za-z])(?:{words})(?![A-Za-z])", text)]
    if not len(amounts) == len(currencies) == len(periods) == 1:
        return None
    amount = _number(amounts[0][0])
    return (amount * (1000 if amounts[0][1] else 1), currencies.pop(), periods[0]) if amount else None


def typed_of(text):
    """The figure to type for a pay figure's text, None when figure() reads none."""
    read = figure(text)
    return typed(*read) if read else None


# --- the command ---


def amount_of(text):
    """The amount to convert, or an exit: here a figure is typed for the person, so it must have one reading."""
    if re.fullmatch(r"[0-9]+(?:[.,][0-9]{1,2})?", text):
        return float(text.replace(",", "."))
    if re.fullmatch(r"[0-9]+[.,][0-9]{3}", text):
        print(f"fx: {text} reads two ways: write it without a thousands mark", file=sys.stderr)
        sys.exit(2)
    grouped = re.fullmatch(r"[0-9]{1,3}(?:([.,])[0-9]{3})(?:\1[0-9]{3})*(?:(?!\1)[.,]([0-9]{1,2}))?", text)
    if not grouped:
        sys.exit(f"fx: {text[:40]!r} is no amount")
    cents = grouped[2] or ""
    whole = re.sub(r"[.,]", "", text[: len(text) - len(cents) - 1] if cents else text)
    return float(f"{whole}.{cents or 0}")


def rates_in(xml_text, month=""):
    """({currency: units a euro}, day) of the newest day the bank's XML lists, of that month when one is given."""
    days = [el for el in ET.fromstring(xml_text).iter() if el.get("time", "").startswith(month) and el.get("time")]
    if not days:
        return {}, ""
    newest = max(days, key=lambda el: el.get("time"))
    return {"EUR": 1.0, **{el.get("currency"): float(el.get("rate")) for el in newest}}, newest.get("time")


def rates(file, month):
    where = file or ECB.format("hist" if month else "daily")
    try:
        if file:
            with open(file, encoding="utf-8-sig") as f:
                return rates_in(f.read(), month)
        with web.urlopen(urllib.request.Request(where, headers={"User-Agent": "cenk-jobs fx"}), 60) as page:
            return rates_in(page.read().decode("utf-8"), month)
    except (OSError, ET.ParseError, ValueError) as fault:
        sys.exit(f"fx: no rates from {where} ({type(fault).__name__}): save that page and pass --rates <file>")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("amount")
    parser.add_argument("source", metavar="from", type=str.upper)
    parser.add_argument("target", metavar="to", type=str.upper)
    parser.add_argument("--per", choices=PERIODS, required=True)
    parser.add_argument("--on", default="", metavar="YYYY-MM")
    parser.add_argument("--step", type=int, choices=(100,))
    parser.add_argument("--rates", default="")
    a = parser.parse_args(argv)
    if a.on and not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", a.on):
        parser.error("--on takes a month, YYYY-MM")
    amount, given = amount_of(a.amount), f"{a.amount} {a.source} a {a.per}"

    def shown(held):
        return f"typed: {math.ceil(held / 100) * 100 if a.step else typed(held, a.target, a.per)} {a.target}"

    if a.source == a.target:
        print(f"{given}; {shown(amount)}")
        return
    held, day = rates(a.rates, a.on)
    missing = [c for c in (a.source, a.target) if c not in held]
    if missing:
        sys.exit(f"fx: no rate for {', '.join(missing)}" + (f" on {day}" if day else f" in {a.on or 'that file'}"))
    rate = held[a.target] / held[a.source]
    converted = math.ceil(round(amount * rate, 4))
    print(f"{given} = {converted} {a.target}; {shown(converted)} (ECB {rate:.4f}, {day})")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
