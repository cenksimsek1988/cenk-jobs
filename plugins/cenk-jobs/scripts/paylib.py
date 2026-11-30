"""The pay figure typed into a form: rounded up until its significant part ends in 0 or 5.

The significant part is the figure counted in the unit that currency's salaries are usually counted in, rounded up to
a whole number: thousands a year, hundreds a month, tens a day, ones an hour, unless COUNTED_IN names another unit for
the currency (TRY: thousands a month too; JPY: ten thousands). It then goes up to the next whole number ending in 0 or 5, and the typed
figure is that number of units. A figure already there stays as it is.
Examples: 87,920 USD a year -> 87.92 thousand -> 88 -> 90 -> 90,000; 6,667 EUR a month -> 66.67 hundred -> 67 -> 70 ->
7,000; 14,700 EUR a month -> 147 hundred -> 150 -> 15,000; 220,000 TRY a month -> 220 thousand -> 220,000.
Used by fx.py, which prints the typed figure for the session, the funnel and the brief.
figure() reads a pay figure's own text (a job's pay, from PAY_TABLE) and typed_of() rounds it in its own currency and
period: workflow_args.py writes that as the job's pay_typed, and track.py sync checks a prepared salary against it.
That reading takes a posting's text as written: groups of three after "." or "," are thousands ("75.000" is 75000).
fx.py takes an amount typed for a form by its own, stricter rule: such a form is refused there.
"""
import math
import re

PERIODS = ("year", "month", "day", "hour")
UNIT = {"year": 1000, "month": 100, "day": 10, "hour": 1}
# A currency whose salaries are counted in another unit than UNIT gives: {currency: {period: unit}}. Add one where its
# usual way of saying a salary differs. Examples: TRY's "220 bin" a month is counted in thousands, JPY's "500万" a year
# in ten thousands, INR's "15 lakh" a year in hundred thousands.
COUNTED_IN = {"TRY": {"year": 1000, "month": 1000}, "JPY": {"year": 10000, "month": 10000},
              "KRW": {"year": 1000000, "month": 10000}, "INR": {"year": 100000, "month": 1000},
              "HUF": {"month": 1000}, "CZK": {"month": 1000}, "SEK": {"month": 1000}, "NOK": {"month": 1000},
              "DKK": {"month": 1000}, "RUB": {"month": 1000}}


def unit(currency, per):
    """The unit a salary in this currency and period is counted in. Example: ("EUR", "month") -> 100."""
    if per not in UNIT:
        raise ValueError(f"the period is one of {', '.join(PERIODS)}: got {per!r}")
    return COUNTED_IN.get(str(currency).upper(), {}).get(per, UNIT[per])


def typed(amount, currency, per):
    """The figure to type for this amount: rounded up so its significant part ends in 0 or 5. Example: (87920, "USD",
    "year") -> 90000."""
    u = unit(currency, per)
    part = math.ceil(round(float(amount) / u, 6))  # 6 places first: 6700 / 100 is 67.00000000000001 in floating point
    return math.ceil(part / 5) * 5 * u


# A pay figure's text, read only when it holds exactly one amount, one currency and one period: a range, two
# currencies or no period is not read, and nothing is guessed.
_AMOUNT = re.compile(r"(?<![A-Za-z0-9.,])(\d[\d.,]*)(\s?[kK](?![A-Za-z]))?(?![0-9])")
_CURRENCY = re.compile(r"(?<![A-Za-z])[A-Z]{3}(?![A-Za-z])")
_SYMBOL = {chr(0x20AC): "EUR", chr(0xA3): "GBP"}  # the euro and pound signs; a dollar sign names no one currency
_PERIOD = {"year": r"year|yearly|annual|annually|annum|yr", "month": r"month|monthly", "day": r"day|daily",
           "hour": r"hour|hourly|hr"}


def _number(token):
    """A written amount as a number, or None. Examples: "75000", "75,000" and "75.000" are 75000; "62.50" is 62.5."""
    token = token.rstrip(".,")
    if re.fullmatch(r"\d+", token):
        return float(token)
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", token):  # groups of three: thousands
        return float(re.sub(r"[.,]", "", token))
    if re.fullmatch(r"\d+[.,]\d{1,2}", token):  # one or two places after the mark: a decimal part
        return float(token.replace(",", "."))
    return None


def figure(text):
    """(amount, currency, period) of a pay figure's text, or None when it does not hold exactly one of each.
    Examples: "75000 EUR gross a year" -> (75000.0, "EUR", "year"); "70-80k EUR a year" and "75000 EUR" -> None."""
    text = str(text or "")
    amounts = _AMOUNT.findall(text)
    currencies = set(_CURRENCY.findall(text)) | {code for sign, code in _SYMBOL.items() if sign in text}
    periods = [per for per, words in _PERIOD.items() if re.search(rf"(?i)(?<![A-Za-z])(?:{words})(?![A-Za-z])", text)]
    if len(amounts) != 1 or len(currencies) != 1 or len(periods) != 1:
        return None
    amount = _number(amounts[0][0])
    if amount is None or amount <= 0:
        return None
    return amount * (1000 if amounts[0][1] else 1), currencies.pop(), periods[0]


def typed_of(text):
    """The figure to type for a pay figure's text, rounded in its own currency and period, or None when figure()
    reads none. Example: "73200 EUR gross a year" -> 75000."""
    read = figure(text)
    return typed(*read) if read else None
