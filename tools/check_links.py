"""Check same-site HTML links, asset references, and anchors in a static site."""

import argparse
from collections import Counter
from html.parser import HTMLParser
import os
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

SITE = "https://opentanuki.com/"
HOSTS = {"opentanuki.com", "www.opentanuki.com"}


class Document(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.anchors = set()
        self.links = set()
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if not value:
                continue
            if name == "id" or (tag == "a" and name == "name"):
                self.anchors.add(value)
            if name in {"href", "src"}:
                self.links.add(value)


def check(root):
    docs = {}
    for directory, _, names in os.walk(root, followlinks=True):
        for name in names:
            if name.endswith(".html"):
                path = Path(directory) / name
                docs[path] = Document(path.read_text(encoding="utf-8"))
    checks = 0
    broken = Counter()
    examples = {}
    for path, document in docs.items():
        relative = path.relative_to(root).as_posix()
        address = SITE + (relative.removesuffix("index.html") if path.name == "index.html" else relative)
        for link in document.links:
            target = urlsplit(urljoin(address, link))
            if target.scheme not in {"http", "https"} or target.hostname not in HOSTS:
                continue
            checks += 1
            destination = root / unquote(target.path).lstrip("/")
            if destination.is_dir():
                destination /= "index.html"
            fragment = unquote(target.fragment)
            failure = ""
            if not destination.is_file():
                failure = "missing file"
            elif fragment and destination in docs and fragment not in docs[destination].anchors:
                failure = "missing anchor"
            if failure:
                key = (failure, target.path, fragment)
                broken[key] += 1
                examples.setdefault(key, (relative, link))
    for (status, path, fragment), count in sorted(broken.items()):
        relative, link = examples[(status, path, fragment)]
        print(f"{status}: {path}{'#' + fragment if fragment else ''} ({count} references, e.g. {relative}: {link})")
    print(f"{len(docs)} HTML files, {checks} internal links, {sum(broken.values())} broken links")
    return bool(broken)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", nargs="?", type=Path, default=Path(__file__).resolve().parents[1] / "public")
    args = parser.parse_args()
    if not (args.site / "index.html").is_file():
        parser.error(f"no site built in {args.site}")
    return int(check(args.site.absolute()))


if __name__ == "__main__":
    raise SystemExit(main())
