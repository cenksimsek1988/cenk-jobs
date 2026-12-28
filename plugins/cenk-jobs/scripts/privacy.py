"""What never leaves the records in plain sight: pay figures, and the folder names that hold the person's account.

no_pay errs on the safe side: it may hide a number that is no pay, and never the other way round. Example: "the posting
pays EUR 80,000 a year" becomes "the posting pays [private]".
"""

import os
import re

_CURRENCY = (
    r"(?:(?<![A-Za-z])(?:EUR|USD|GBP|SEK|CHF|euros?|(?-i:TRY|PLN|NOK|DKK|CZK|HUF|AUD|JPY))(?![A-Za-z])"
    r"|€|\$|£|₺|₹|¥|zł)"
)
_RARE = r"(?<![A-Za-z])(?-i:CAD|TL|INR)(?![A-Za-z])"  # "3 CAD models", "a TL role": only beside a large figure
_GAP = r"[' \u00a0\u202f]"  # between a figure's thousands
_TO = r"\s?(?:-|–|—|to)\s?"
_K = r"\d[\d.,]*\s?[kK](?![a-z])"
_FIGURE = r"\d[\d.,]*(?:" + _GAP + r"\d{3}(?!\d))*(?:,-)?(?:\s?[kK](?![a-z]))?"
_LARGE = r"(?:(?:\d{1,3}(?:(?:[.,]|" + _GAP + r")\d{3}(?!\d))+|\d{4,})(?:[.,]\d{1,2}(?!\d))?(?:,-)?|" + _K + ")"
_PER = r"(?:\s?(?:/|per\s|an?\s)\s?(?:h|hr|hour|day|month|year|yr|annum)\b)"
_RANGE = _FIGURE + r"(?:" + _TO + r"(?:" + _CURRENCY + r"\s?)?" + _FIGURE + r")?"
_COUNTED = (  # "50k-100k employees" counts something else
    r"(?!\s*(?:users?|people|persons?|employees?|staff|customers?|clients?|members?|followers?|subscribers?|downloads?"
    r"|installs?|requests?|rows?|records?|lines?|stars?|views?|visits?|visitors?|devices?|jobs?|postings?|applicants?"
    r"|candidates?|words?|items?|orders?|transactions?|events?|messages?|tests?)\b)"
)
_PAY_WORD = (  # kept: it says what was hidden
    r"(\b(?:pays?|paid|offer(?:s|ed)?|ask(?:s|ed|ing)?|band|range|base|expect(?:s|ed|ing|ations?)?|wants?|wanted|comp"
    r"|compensation|TC|OTE|budget|RAL|stipendio|retribuzione|Gehalt|Jahresgehalt|Lohn|salario|sueldo|salaire"
    r"|rémunération|maaş|ücret)\b)[^.;\d]{0,20}?"
)
_AFTER = r"\s?(?:gross|net|base|brutto|netto|lordo|lordi|netti|RAL)\b"
_PAID = (  # after a pay word: a figure with thousands, five digits, or four beside a currency or a period
    r"(?:\d{1,3}(?:(?:[.,]|" + _GAP + r")\d{3}(?!\d))+(?:[.,]\d{1,2}(?!\d))?(?:,-)?"
    r"|(?:\d{5,}(?:[.,]\d{1,2}(?!\d))?(?:,-)?|\d{4}(?=\s?(?:k€|" + _CURRENCY + "|" + _RARE + ")|" + _PER + "))"
    r"(?![-/]\d{2}(?!\d)))"  # "asked 2026-11-20" and "offer 2026/27" name days
)
_TAIL = r"(?:\s?(?:k€|" + _CURRENCY + "|" + _RARE + "))?" + _PER + "?"

PAY = re.compile(
    "(?i)"
    + "|".join(
        (
            _CURRENCY + r"\s?" + _RANGE + r"(?:\s?" + _CURRENCY + ")?" + _PER + "?",
            _RANGE + r"\s?(?:k€|" + _CURRENCY + ")" + _PER + "?",
            _RARE + r"\s?" + _LARGE + "(?:" + _TO + _LARGE + ")?" + _PER + "?",
            _LARGE + "(?:" + _TO + _LARGE + r")?\s?" + _RARE + _PER + "?",
            _RANGE + r"\s?/\s?(?:h|hr|hour|day|month|year)\b",
            _PAY_WORD + r"(?:\d[\d.,]*\s?[kK]?" + _TO + ")?" + _K + _COUNTED + _TAIL,
            _PAY_WORD + _PAID + "(?:" + _TO + _PAID + ")?" + _TAIL,
            r"(?:\d[\d.,]*\s?[kK]?" + _TO + ")?(?:" + _K + "|" + _PAID + ")" + _AFTER,
            r"(?<![\w.,])" + _K + _TO + _K + _COUNTED + _TAIL,
            r"(?<![\w.,])(?:\d+" + _TO + r")?\d{2,}(?:[.,]\d{1,2})?\s?(?:an|per)\s(?:hour|hr)\b",
            r"(?<![\w.,])(?:\d+" + _TO + r")?\d{3,}(?:[.,]\d{1,2})?\s?(?:a|per)\sday\b",
            r"\bsalary\b[^.;]*|\brate\b[^.;]*\d[^.;]*",
        )
    )
)


def no_pay(text):
    """A text with every pay figure as "[private]"."""
    hidden = PAY.sub(lambda m: " ".join([g for g in m.groups() if g] + ["[private]"]), str(text or ""))
    return re.sub(r"\s{2,}", " ", hidden).strip()


def no_home(text):
    """A text with the home folder as "~": its name is often the person's own."""
    home = [re.escape(part) for part in re.split(r"[\\/]+", os.path.expanduser("~")) if part]
    if len(home) < 2:
        return text
    lead = r"[\\/]+" if os.path.expanduser("~")[:1] in "\\/" else ""
    return re.sub("(?i)" + lead + r"[\\/]+".join(home) + r"(?![\w-])", "~", text)
