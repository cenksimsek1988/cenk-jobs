"""The scripts' one way to the web (0.109.0): http and https links only, on the first request and on every redirect.

A job's link is written by an agent from a page nobody checked, or by track.py set; urllib's own urlopen also reads
file, ftp and data links, so a posting's saved text could have been a local file (file:///C:/<folder>/job-search.env).
Every script that reads the web opens through urlopen below; a link of another scheme is refused (NotWeb, an
OSError like every other link that cannot be read), and the records refuse it when it is saved (track.py).
"""
import urllib.error
import urllib.parse
import urllib.request

SCHEMES = ("http", "https")


class NotWeb(urllib.error.URLError):
    """A link that is no http or https link: refused before any request, on a redirect too."""


def scheme(url):
    """A link's scheme, lower case, "" when it has none. Example: "FILE:///C:/x" -> "file"; "acme.example/1" -> ""."""
    return urllib.parse.urlsplit(str(url or "").strip()).scheme.lower()


def web_link(url):
    """True for an http or https link with a host. Example: "https://acme.example/jobs/1" -> True; "file:///C:/x",
    "data:text/plain,x" and "acme.example/1" -> False."""
    parts = urllib.parse.urlsplit(str(url or "").strip())
    return parts.scheme.lower() in SCHEMES and bool(parts.hostname)


def not_kept(key, url):
    """The one line that refuses a link to keep: of another scheme than http or https, or a Windows path (its drive
    letter reads as a scheme); "" for a web link, an empty one or one with no scheme (no script reads that).
    Example: not_kept("apply_url", "file:///C:/x") -> "apply_url= is no web link (file:): only http and https are
    kept"."""
    got = scheme(url)
    if not got or got in SCHEMES:
        return ""
    return f"{key}= is no web link ({got}:): only http and https are kept"


class Redirects(urllib.request.HTTPRedirectHandler):
    """urllib's redirects (301, 302, 303, 307, 308), but only to an http or https link: its own also follows ftp."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not web_link(newurl):
            raise NotWeb(f"a redirect to no web link ({scheme(newurl) or 'no scheme'}:): only http and https are read")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def opener():
    """An opener with urllib's default handlers but the file, ftp and data ones: a link of those schemes reaches the
    unknown-scheme handler, which refuses it."""
    built = urllib.request.OpenerDirector()
    for handler in (urllib.request.ProxyHandler(), urllib.request.UnknownHandler(), urllib.request.HTTPHandler(),
                    urllib.request.HTTPSHandler(), urllib.request.HTTPDefaultErrorHandler(), Redirects(),
                    urllib.request.HTTPErrorProcessor()):
        built.add_handler(handler)
    return built


OPENER = opener()


def urlopen(target, timeout):
    """urllib.request.urlopen for an http or https link (a text or a Request); another raises NotWeb before any
    request. Example: urlopen("file:///C:/x", 30) -> NotWeb "not a web link (file:)"."""
    url = target.full_url if isinstance(target, urllib.request.Request) else str(target or "")
    if not web_link(url):
        raise NotWeb(f"not a web link ({scheme(url) or 'no scheme'}:): only http and https are read")
    return OPENER.open(target, timeout=timeout)
