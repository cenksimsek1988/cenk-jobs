"""Employer names: when two are one employer. "Acme GmbH" is "ACME", "Acme (Globex)" is both "Acme" and "Globex", and
"Ranking AG" is not "SE Ranking".

A name has whole keys and bracket keys, both lower case, without accents and without a legal form at the end. Two names
are one employer when they share a key that is whole on at least one side: a word in brackets on both sides ("(agency)")
never joins them.
"""

import functools
import re
import unicodedata

import jsenv

LEGAL = set(
    "inc incorporated ltd limited llc plc gmbh ag bv nv sa spa srl sas sarl oy oyj ab as asa aps kg co corp "
    "corporation company se group holding holdings".split()
)
BOARD = re.compile(r"\s*\((greenhouse|lever|ashby|smartrecruiters|workable|linkedin)\)\s*$", re.I)


def _is_sign(char):
    """Example: the trade mark sign, a superscript."""
    return unicodedata.category(char).startswith("S") or unicodedata.decomposition(char).startswith("<super>")


def words(text):
    """A text as plain words. A sign goes first: folding would make letters of it ("Acme" + trade mark: "acmetm")."""
    text = "".join(" " if _is_sign(char) else char for char in str(text))
    return " ".join(re.sub(r"[\W_]+", " ", jsenv.fold(text).lower().replace(".", "")).split())


def _cut(text):
    """The words of a text without the legal forms at their end: "Acme Holding GmbH" is "acme"."""
    out = words(text).split()
    while out and out[-1] in LEGAL:
        out.pop()
    return " ".join(out)


def _joined(parts, cut):
    return " ".join(filter(None, map(cut, parts)))


def _keys(name):
    whole = set()
    for parts in (re.split(r"[()]", name), [re.sub(r"\([^)]*\)", " ", name)]):  # with the brackets, without them
        key = _joined(parts, _cut)
        if len(key) < 2:  # "A Co" keeps its legal form
            key = _joined(parts, words)
        if len(key) >= 2:
            whole.add(key)
    bracket = {key for key in map(_cut, re.findall(r"\(([^)]*)\)", name)) if len(key) >= 2} - whole
    if not whole and not bracket and name.strip():  # nothing but signs, or one letter
        whole.add(" ".join(jsenv.plain(name).split()))
    return whole, bracket


@functools.lru_cache(maxsize=8192)
def keys(name):
    """(whole keys, bracket keys). Example: "Acme (Globex)" has {"acme globex", "acme"} and {"globex"}."""
    name = BOARD.sub("", str(name or ""))
    whole, bracket = _keys(name)
    if re.search("[ßẞ]", name):  # both spellings, "ss" too
        more_whole, more_bracket = _keys(re.sub("[ßẞ]", "ss", name))
        whole, bracket = whole | more_whole, bracket | more_bracket
    return frozenset(whole), frozenset(bracket)


def same(one, two):
    (whole, bracket), (other_whole, other_bracket) = keys(one), keys(two)
    return bool(whole & (other_whole | other_bracket) or bracket & other_whole)


def covers(group, unit):
    """Whether a group's name covers another's: "Acme" covers "Acme Cloud Services", by whole words."""

    def starts(some, others):
        return any(m == k or m.startswith(k + " ") for k in some for m in others)

    return starts(group[0], unit[0] | unit[1]) or starts(group[1], unit[0])


def filed(name):
    """The keys to file a name under, so that `sought` of any name of the same employer meets them."""
    whole, bracket = keys(name)
    return {("whole", k) for k in whole} | {("bracket", k) for k in bracket}


def sought(name):
    whole, bracket = keys(name)
    return {(side, k) for k in whole for side in ("whole", "bracket")} | {("whole", k) for k in bracket}
