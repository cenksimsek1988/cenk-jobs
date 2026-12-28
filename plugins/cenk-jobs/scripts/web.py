"""The scripts' one way to the web, and what a page's markup says as text.

Only http and https links are opened, on the first request and on every redirect: a posting's link is copied from a page
nobody checked, and must never open a local file (file:///C:/...).
"""

import functools
import html
import http.client
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

SCHEMES = ("http", "https")
AGENT = {"User-Agent": "Mozilla/5.0 (job-search assistant)"}
GAP = 3.0  # seconds between two calls of one host
RETRY = 20  # seconds before a page that answered 429 (too many requests) is asked once more


class NotWeb(urllib.error.URLError):
    """A link that is no http or https link: refused before any request."""


def scheme(url):
    return urllib.parse.urlsplit(str(url or "").strip()).scheme.lower()


def web_link(url):
    parts = urllib.parse.urlsplit(str(url or "").strip())
    return parts.scheme.lower() in SCHEMES and bool(parts.hostname)


def not_kept(key, url):
    """The line that refuses a link to keep, "" for a web link, an empty one or one with no scheme."""
    got = scheme(url)
    return f"{key}= is no web link ({got}:): only http and https are kept" if got and got not in SCHEMES else ""


class Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not web_link(newurl):
            raise NotWeb(f"a redirect to no web link ({scheme(newurl) or 'no scheme'}:)")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _opener():
    """urllib's opener without its file, ftp and data handlers."""
    built = urllib.request.OpenerDirector()
    for handler in (
        *(urllib.request.ProxyHandler(), urllib.request.UnknownHandler(), urllib.request.HTTPHandler()),
        *(urllib.request.HTTPSHandler(), urllib.request.HTTPDefaultErrorHandler(), Redirects()),
        urllib.request.HTTPErrorProcessor(),
    ):
        built.add_handler(handler)
    return built


OPENER = _opener()


def urlopen(target, timeout):
    """urllib.request.urlopen for a web link, a text or a Request."""
    url = target.full_url if isinstance(target, urllib.request.Request) else str(target or "")
    if not web_link(url):
        raise NotWeb(f"not a web link ({scheme(url) or 'no scheme'}:): only http and https are read")
    return OPENER.open(target, timeout=timeout)


_last_call = {}  # host: when it was called last


def get(url):
    """(a page's text, its address after redirects). One host gets a call every GAP seconds; a 429 is tried once more.
    A page that cannot be read is an OSError; its `code` is the HTTP code, when there was an answer."""
    host = urllib.parse.urlsplit(str(url)).netloc
    for last_try in (False, True):
        time.sleep(max(0.0, GAP - (time.monotonic() - _last_call.get(host, -GAP))))
        _last_call[host] = time.monotonic()
        try:
            with urlopen(urllib.request.Request(url, headers=AGENT), 30) as answer:
                raw, charset = answer.read(), answer.headers.get_content_charset() or "utf-8"
                try:
                    return raw.decode(charset, errors="replace"), answer.geturl()
                except LookupError:  # a charset Python does not know
                    return raw.decode("utf-8", errors="replace"), answer.geturl()
        except urllib.error.HTTPError as fault:
            if fault.code != 429 or last_try:
                raise
            time.sleep(RETRY)
        except (ValueError, http.client.HTTPException) as fault:  # a cut answer, a bad address
            raise OSError(f"{type(fault).__name__} {fault}"[:120]) from fault


def why(fault):
    """A failed read in a few words. Example: "HTTP 503", "TimeoutError"."""
    code = getattr(fault, "code", None)
    return f"HTTP {code}" if code else (str(fault) or type(fault).__name__)[:120]


# --- a page's markup ---


class _Text(HTMLParser):
    """The text a reader sees, with paragraph and list breaks; no scripts and styles."""

    HIDDEN = ("script", "style", "noscript", "svg")
    BREAK = ("p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "section", "tr")

    def __init__(self):
        super().__init__()
        self.parts, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.HIDDEN:
            self.hidden += 1
        elif tag in self.BREAK:
            self.parts.append({"li": "\n- ", "h1": "\n\n### ", "h2": "\n\n### ", "h3": "\n\n### "}.get(tag, "\n"))

    def handle_endtag(self, tag):
        if tag in self.HIDDEN:
            self.hidden = max(0, self.hidden - 1)
        elif tag in self.BREAK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def to_text(markup):
    parser = _Text()
    parser.feed(str(markup or ""))
    text = re.sub(r"[ \t\xa0]+", " ", "".join(parser.parts))
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"\n +", "\n", text)).strip()


LD_JSON = re.compile(r"(?is)<script[^>]*application/ld\+json[^>]*>(.*?)</script>")


def job_posting(page):
    """The JobPosting object of a page's JSON-LD, which career sites carry for search engines; {} when it has none."""
    todo = []
    for block in LD_JSON.findall(page):
        for raw in (block.strip(), html.unescape(block.strip())):
            try:
                todo.append(json.loads(raw, strict=False))
                break
            except ValueError:
                continue
    while todo:
        item = todo.pop(0)
        if isinstance(item, list):
            todo += item
        elif isinstance(item, dict):
            if "JobPosting" in str(item.get("@type")):
                return item
            todo += item.get("@graph") or []
    return {}


@functools.lru_cache(maxsize=64)
def json_at(url):
    """A public API's answer, read once a run."""
    return json.loads(get(url)[0])
