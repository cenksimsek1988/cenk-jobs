"""The settings file: one table says what a key may hold, and a new person's file is made from it."""

import re
import sys

import pytest
from conftest import PLUGIN, SCRIPTS

sys.path.insert(0, str(SCRIPTS))
import jsenv  # noqa: E402
import settings  # noqa: E402


def code():
    """Every script that reads a key, without the two files whose tables name them all."""
    files = [*SCRIPTS.glob("*.py"), *(PLUGIN / "cloud").glob("*.*"), *(PLUGIN / "workflows").glob("*.js")]
    return "\n".join(f.read_text(encoding="utf-8") for f in files if f.name not in ("settings.py", "jsenv.py"))


def test_every_key_a_script_reads_is_in_the_table_and_every_key_of_the_table_is_read():
    text = code()
    asked = set(re.findall(r"""env(?:\.get|\.path)?[(\[]\s*["']([A-Z][A-Z_]+)["']""", text))
    asked |= set(re.findall(r"""settings\.(?:value|words)\((?:rec\.)?env, ["']([A-Z_]+)["']""", text))
    known = set(settings.SETTINGS) | set(jsenv.PATHS)
    assert not asked - known
    assert not {key for key in known if not re.search(rf"\b{key}\b", text)}


def test_every_default_is_a_value_its_key_takes():
    assert not [key for key, (default, *_) in settings.SETTINGS.items() if settings.fault(key, default)]


@pytest.mark.parametrize(
    "pair, code", [("LETTERS=Never", 0), ("LETTERS=sometimes", 1), ("LETER=never", 1), ("PLACES=Rome, Italy", 0)]
)
def test_a_setting_is_checked_before_it_is_written(home, cli, pair, code):
    env = home / "job-search.env"
    before = env.read_text(encoding="utf-8")
    cli("settings.py", "set", "APPLY_FITS=high", pair, code=code)
    after = env.read_text(encoding="utf-8")
    assert (after == before) if code else ("APPLY_FITS=high" in after and after.count("APPLY_FITS=") == 1)


def test_writing_a_setting_leaves_the_other_lines_as_they_are(home, cli):
    env = home / "job-search.env"
    env.write_bytes(b"\xef\xbb\xbf# mine\r\nLETTERS=asked\r\n\r\nPLACES=Rome")
    cli("settings.py", "set", "LETTERS=never", "CALENDAR=self")
    assert env.read_bytes() == b"\xef\xbb\xbf# mine\r\nLETTERS=never\r\n\r\nPLACES=Rome\r\nCALENDAR=self\r\n"


def test_the_least_pay_is_never_printed(cli):
    said = cli("settings.py", "set", "AD_PAY_MIN=40000 EUR") + cli("settings.py", "show")
    assert "AD_PAY_MIN=(set)" in said and "=40000" not in said


def test_the_setup_check_lists_a_key_nothing_reads(home, cli):
    with open(home / "job-search.env", "a", encoding="utf-8") as f:
        f.write("PIPELINE=apply/pipeline.json\nLETTERS=sometimes\n")
    said = cli("check_setup.py", code=1)
    assert "PIPELINE" in said and "LETTERS takes asked|always|never" in said


def test_a_gmail_label_of_the_persons_own_is_a_known_setting(home, cli):
    cli("settings.py", "set", "GMAIL_DONE_LABEL=Jobs/Handled")
    assert "GMAIL_DONE_LABEL" not in cli("check_setup.py", code=None)
    assert '-label:"Jobs/Handled"' in cli("mail.py", "query")
