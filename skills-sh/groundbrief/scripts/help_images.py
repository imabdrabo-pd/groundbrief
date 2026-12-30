#!/usr/bin/env python3
"""Find and save the product screenshots in a public help article or FAQ page.

    python3 help_images.py list URL
        Show each image with its number, alt text, heading and the text before it.
    python3 help_images.py save URL 2 3 5 --out img --name rival-waitlist
        Save images 2, 3 and 5 as img/rival-waitlist-1.png, -2.png, -3.png.

Python 3.8+, standard library only. It reads one public page at a time, follows
the site's robots.txt and never signs in. Pages that build themselves with
JavaScript may show no images here: use a browser for those.
"""
import argparse
import http.client
import ipaddress
import re
import shutil
import socket
import ssl
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path

AGENT = "Mozilla/5.0 (compatible; groundbrief/1.1)"
MAX_PAGE, MAX_IMAGE = 8_000_000, 15_000_000
MAX_WIDTH = 1400
# Whole words only, so "logout" is not taken for a logo.
SKIP = re.compile(r"(?<![a-z])(logo|icon|avatar|favicon|sprite|badge|emoji|pixel|spinner|flag)s?(?![a-z])", re.I)


class HelpError(Exception):
    """Something the user should read, not a crash."""


def public_addresses(host):
    """Look a host up and allow public addresses only, so a page can't point us at the local network."""
    try:
        found = [i[4][0].split("%")[0] for i in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)]
    except (socket.gaierror, UnicodeError):
        raise HelpError(f"Can't find {host}.")
    if not found or not all(ipaddress.ip_address(a).is_global for a in found):
        raise HelpError(f"{host} is not a public address.")
    return found


def check_url(url):
    try:
        parts = urllib.parse.urlsplit(url)
        good = parts.scheme in ("http", "https") and parts.hostname
    except ValueError:
        good = False
    if not good:
        raise HelpError(f"Not a web address: {url}")
    public_addresses(parts.hostname)


def connect_public(address, *args, **kwargs):
    """Connect to the very address that was checked. A second lookup could give another one."""
    problem = None
    for ip in public_addresses(address[0]):
        try:
            return socket.create_connection((ip, address[1]), *args, **kwargs)
        except OSError as e:
            problem = e
    raise problem


def pinned(connection, request):
    """The connection class, set to use connect_public. A proxy makes its own connection."""
    if request.has_proxy() or getattr(request, "_tunnel_host", None):
        return connection

    def make(*args, **kwargs):
        made = connection(*args, **kwargs)
        made._create_connection = connect_public
        return made
    return make


class PublicHTTP(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(pinned(http.client.HTTPConnection, req), req)


class PublicHTTPS(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(pinned(http.client.HTTPSConnection, req), req, context=self._context)


class Redirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, robots=False):
        self.robots = robots

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        if self.robots:
            check_robots(newurl)
        # Python before 3.11 doesn't know 308. It means the same as 307 here.
        return super().redirect_request(req, fp, 307 if code == 308 else code, msg, headers, newurl)

    http_error_308 = urllib.request.HTTPRedirectHandler.http_error_302


def get(url, limit, robots=False):
    """Download one address. With robots, also follow the robots.txt of every page it redirects to."""
    check_url(url)
    try:
        request = urllib.request.Request(quote(url), headers={"User-Agent": AGENT, "Accept-Language": "en,ar;q=0.8"})
        opener = urllib.request.build_opener(PublicHTTP, PublicHTTPS, Redirects(robots))
        with opener.open(request, timeout=15) as response:
            data = response.read(limit + 1)
            final, charset = response.geturl(), response.headers.get_content_charset()
    except urllib.error.HTTPError as e:
        raise HelpError(f"{url} answered {e.code}. If it opens in a browser, use a browser instead.")
    except (urllib.error.URLError, OSError, ValueError, http.client.HTTPException) as e:
        reason = getattr(e, "reason", e)
        if too_old_for(e):
            raise HelpError(f"Couldn't open {url}: this Python ({sys.version.split()[0]}) is too old for the site's "
                            "secure connection (TLS 1.3). The site has not refused. "
                            "Run the script with a newer Python 3, or use a browser.")
        raise HelpError(f"Couldn't open {url}: {reason}")
    if len(data) > limit:
        raise HelpError(f"{url} is too large.")
    return data, final, charset


def too_old_for(error):
    """Whether a secure connection failed because this Python can't speak TLS 1.3, as on macOS's built-in one."""
    reason = getattr(error, "reason", None)
    problem = reason if isinstance(reason, ssl.SSLError) else error  # urllib wraps the real one
    return (isinstance(problem, ssl.SSLError) and not ssl.HAS_TLSv1_3
            and any(word in str(problem).upper() for word in ("PROTOCOL_VERSION", "HANDSHAKE_FAILURE")))


def quote(url):
    return urllib.parse.quote(url, safe="%/:=&?~#+!$,;'@()*[]")


def check_robots(url):
    parts = urllib.parse.urlsplit(url)
    try:
        data, _, _ = get(f"{parts.scheme}://{parts.netloc}/robots.txt", 1_000_000)
    except HelpError:
        return  # no readable robots.txt
    rules = urllib.robotparser.RobotFileParser()
    rules.parse(data.decode("utf-8", "replace").splitlines())
    if not rules.can_fetch("groundbrief", url):
        raise HelpError(f"{parts.netloc} asks automated tools not to read this page. Use another source.")


class Article(HTMLParser):
    """Collect images along with the heading and text that lead to them."""

    def __init__(self, base):
        super().__init__()
        self.base, self.images, self.skipped, self.seen = base, [], [], set()
        self.title = self.heading = self.text = ""
        self.mode, self.muted = None, 0
        self.inside, self.headers = 0, []  # depth in article, and whether each open header is the site's

    def handle_starttag(self, tag, attrs):
        attrs = {k: v or "" for k, v in attrs}
        if tag in ("script", "style", "noscript", "nav", "footer"):
            self.muted += 1
        elif tag == "header":
            self.headers.append(not self.inside)
        elif tag == "article":
            self.inside += 1
        elif tag == "title" and not self.title:
            self.mode = "title"
        elif re.fullmatch(r"h[1-6]", tag):
            self.mode, self.heading, self.text = "heading", "", ""
        elif tag in ("p", "li"):
            self.text = ""
        elif tag == "img" and not self.muted:
            self.add(attrs)

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "nav", "footer"):
            self.muted = max(0, self.muted - 1)
        elif tag == "header" and self.headers:
            self.headers.pop()
        elif tag == "article":
            self.inside = max(0, self.inside - 1)
        elif tag == "title" or re.fullmatch(r"h[1-6]", tag):
            self.mode = None

    def handle_data(self, data):
        if self.mode == "title":
            self.title += data
        elif self.mode == "heading":
            self.heading += data
        elif not self.muted and not any(self.headers):
            self.text = (self.text + data)[-400:]

    def add(self, attrs):
        source = plain = next((attrs[k] for k in ("data-src", "data-original", "data-lazy-src", "src")
                       if attrs.get(k) and not attrs[k].startswith("data:")), "")
        options = attrs.get("srcset") or attrs.get("data-srcset") or ""
        widths = [w for w in re.findall(r"([^\s,]\S*)\s+(\d+)w", options) if not w[0].startswith("data:")]
        if widths:
            source = max(widths, key=lambda w: int(w[1]))[0]
        if not source:
            return
        try:
            url = urllib.parse.urljoin(self.base, source.strip())
            plain = urllib.parse.urljoin(self.base, plain.strip()) if plain else url
            name = urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1]
        except ValueError:
            return  # a malformed address
        small = any(re.fullmatch(r"\d+", attrs.get(k, "")) and int(attrs[k]) < 120 for k in ("width", "height"))
        if url in self.seen or small or name.lower().endswith(".svg"):
            return
        word = SKIP.search(f"{name} {attrs.get('class', '')}")
        reason = "in the site header" if any(self.headers) else f'named "{word.group(0)}"' if word else ""
        if reason and any(i["url"] == url for i in self.skipped):
            return
        self.skipped = [i for i in self.skipped if i["url"] != url]
        if not reason:
            self.seen.add(url)
        clean = lambda s: re.sub(r"\s+", " ", s).strip()
        (self.skipped if reason else self.images).append({
                            "url": url, "fallback": plain, "reason": reason, "alt": clean(attrs.get("alt", "")),
                            "heading": clean(self.heading), "text": clean(self.text)[-200:]})


def read_article(url):
    check_robots(url)
    data, final, charset = get(url, MAX_PAGE, robots=True)
    article = Article(final)
    try:
        article.feed(data.decode(charset or "utf-8", "replace"))
    except LookupError:
        article.feed(data.decode("utf-8", "replace"))
    article.title = re.sub(r"\s+", " ", article.title).strip()
    return article


def extension(data):
    """The real image type, read from the file itself."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


def shrink(path):
    """Scale wide images down if a tool for it is installed. Moving images are left alone."""
    if path.suffix == ".gif":
        return
    if shutil.which("magick"):
        command = ["magick", str(path), "-resize", f"{MAX_WIDTH}x>", str(path)]
    elif shutil.which("sips") and path.suffix in (".png", ".jpg"):
        info = subprocess.run(["sips", "-g", "pixelWidth", str(path)], capture_output=True, text=True).stdout
        width = re.search(r"pixelWidth: (\d+)", info)
        if not width or int(width.group(1)) <= MAX_WIDTH:
            return
        command = ["sips", "--resampleWidth", str(MAX_WIDTH), str(path)]
    else:
        return
    subprocess.run(command, capture_output=True)


def download(image):
    """The largest version, or the plain one if that can't be opened."""
    try:
        return get(image["url"], MAX_IMAGE)[0]
    except HelpError:
        if image["fallback"] == image["url"]:
            raise
        return get(image["fallback"], MAX_IMAGE)[0]


def use_utf8():
    """Windows may default to an encoding without Arabic, which would stop the script mid-print."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Find and save screenshots from a public help article.")
    sub = parser.add_subparsers(dest="command", required=True)
    show = sub.add_parser("list", help="show the images on a page")
    show.add_argument("url")
    save = sub.add_parser("save", help="save images by number")
    save.add_argument("url")
    save.add_argument("numbers", nargs="+", type=int)
    save.add_argument("--out", default="img", help="folder to save into (default: img)")
    save.add_argument("--name", required=True, help="start of each file name, such as rival-waitlist")
    args = parser.parse_args(argv)
    use_utf8()
    try:
        article = read_article(args.url)
        images = article.images + article.skipped  # skipped ones come last and can still be saved
        if not images:
            raise HelpError("No screenshots found. The page may have none, or may need a browser to load them.")
        if args.command == "list":
            print(f"Article: {article.title or args.url}\n")
            for n, image in enumerate(images, 1):
                if n == len(article.images) + 1:
                    print("\nProbably decoration. Save one by its number if it shows the feature:")
                print(f"{n}. {image['url']}" + (f" ({image['reason']})" if image["reason"] else ""))
                for label in ("heading", "text", "alt"):
                    if image[label]:
                        print(f"   {label}: {image[label]}")
            return 0
        if not re.fullmatch(r"[\w-]+", args.name):
            raise HelpError("--name can only use letters, numbers, - and _.")
        wrong = [n for n in args.numbers if not 1 <= n <= len(images)]
        if wrong:
            raise HelpError(f"There is no image {wrong[0]}. The page has {len(images)}.")
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        for step, n in enumerate(args.numbers, 1):
            data = download(images[n - 1])
            kind = extension(data)
            if not kind:
                raise HelpError(f"Image {n} is not a PNG, JPEG, GIF or WebP file.")
            path = out / f"{args.name}-{step}{kind}"
            path.write_bytes(data)
            shrink(path)
            print(f"Saved {path} ({path.stat().st_size // 1024} KB)")
    except HelpError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
