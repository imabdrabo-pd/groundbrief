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
import ipaddress
import re
import shutil
import socket
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path

AGENT = "Mozilla/5.0 (compatible; domain-intelligence-brief/2.0)"
MAX_PAGE, MAX_IMAGE = 8_000_000, 15_000_000
MAX_WIDTH = 1400
SKIP = re.compile(r"logo|icon|avatar|favicon|sprite|badge|emoji|pixel|spinner|flag", re.I)


class HelpError(Exception):
    """Something the user should read, not a crash."""


def check_url(url):
    """Allow public web addresses only, so a page can't point us at the local network."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise HelpError(f"Not a web address: {url}")
    try:
        found = socket.getaddrinfo(parts.hostname, None)
    except socket.gaierror:
        raise HelpError(f"Can't find {parts.hostname}.")
    if not all(ipaddress.ip_address(i[4][0].split("%")[0]).is_global for i in found):
        raise HelpError(f"{parts.hostname} is not a public address.")


class Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def get(url, limit):
    check_url(url)
    request = urllib.request.Request(quote(url), headers={"User-Agent": AGENT, "Accept-Language": "en,ar;q=0.8"})
    try:
        with urllib.request.build_opener(Redirects).open(request, timeout=15) as response:
            data = response.read(limit + 1)
            final, charset = response.geturl(), response.headers.get_content_charset()
    except urllib.error.HTTPError as e:
        raise HelpError(f"{url} answered {e.code}. If it opens in a browser, use a browser instead.")
    except (urllib.error.URLError, OSError) as e:
        raise HelpError(f"Couldn't open {url}: {getattr(e, 'reason', e)}")
    if len(data) > limit:
        raise HelpError(f"{url} is too large.")
    return data, final, charset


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
    if not rules.can_fetch("domain-intelligence-brief", url):
        raise HelpError(f"{parts.netloc} asks automated tools not to read this page. Use another source.")


class Article(HTMLParser):
    """Collect images along with the heading and text that lead to them."""

    def __init__(self, base):
        super().__init__()
        self.base, self.images, self.seen = base, [], set()
        self.title = self.heading = self.text = ""
        self.mode, self.muted = None, 0

    def handle_starttag(self, tag, attrs):
        attrs = {k: v or "" for k, v in attrs}
        if tag in ("script", "style", "noscript", "nav", "header", "footer"):
            self.muted += 1
        elif tag == "title" and not self.title:
            self.mode = "title"
        elif re.fullmatch(r"h[1-6]", tag):
            self.mode, self.heading, self.text = "heading", "", ""
        elif tag in ("p", "li"):
            self.text = ""
        elif tag == "img" and not self.muted:
            self.add(attrs)

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "nav", "header", "footer"):
            self.muted = max(0, self.muted - 1)
        elif tag == "title" or re.fullmatch(r"h[1-6]", tag):
            self.mode = None

    def handle_data(self, data):
        if self.mode == "title":
            self.title += data
        elif self.mode == "heading":
            self.heading += data
        elif not self.muted:
            self.text = (self.text + data)[-400:]

    def add(self, attrs):
        source = next((attrs[k] for k in ("data-src", "data-original", "data-lazy-src", "src")
                       if attrs.get(k) and not attrs[k].startswith("data:")), "")
        options = attrs.get("srcset") or attrs.get("data-srcset") or ""
        widths = re.findall(r"(\S+)\s+(\d+)w", options)
        if widths:
            source = max(widths, key=lambda w: int(w[1]))[0]
        if not source:
            return
        url = urllib.parse.urljoin(self.base, source.strip())
        small = any(re.fullmatch(r"\d+", attrs.get(k, "")) and int(attrs[k]) < 120 for k in ("width", "height"))
        name = urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1]
        if url in self.seen or small or name.lower().endswith(".svg") or SKIP.search(f"{name} {attrs.get('class', '')}"):
            return
        self.seen.add(url)
        clean = lambda s: re.sub(r"\s+", " ", s).strip()
        self.images.append({"url": url, "alt": clean(attrs.get("alt", "")),
                            "heading": clean(self.heading), "text": clean(self.text)[-200:]})


def read_article(url):
    check_robots(url)
    data, final, charset = get(url, MAX_PAGE)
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
    try:
        article = read_article(args.url)
        if not article.images:
            raise HelpError("No screenshots found. The page may have none, or may need a browser to load them.")
        if args.command == "list":
            print(f"Article: {article.title or args.url}\n")
            for n, image in enumerate(article.images, 1):
                print(f"{n}. {image['url']}")
                for label in ("heading", "text", "alt"):
                    if image[label]:
                        print(f"   {label}: {image[label]}")
            return 0
        if not re.fullmatch(r"[\w-]+", args.name):
            raise HelpError("--name can only use letters, numbers, - and _.")
        wrong = [n for n in args.numbers if not 1 <= n <= len(article.images)]
        if wrong:
            raise HelpError(f"There is no image {wrong[0]}. The page has {len(article.images)}.")
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        for step, n in enumerate(args.numbers, 1):
            data, _, _ = get(article.images[n - 1]["url"], MAX_IMAGE)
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
