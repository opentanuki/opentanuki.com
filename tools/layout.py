"""The frame shared by every page: header, footer, and status dots."""

from collections import Counter
from hashlib import sha256
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLOGAN = "Open database for algebraic complexity theory and arithmetic algorithms"

def stylesheet_url(path):
    """Use a fresh browser cache key when the stylesheet changes."""
    digest = sha256((ROOT / path).read_bytes()).hexdigest()[:12]
    return f"{path}?v={digest}"


SITE_CSS = stylesheet_url("assets/site.css")

# label and dot color of each overview status, from best to least understood
STATUSES = {
    "well-understood": ("Well understood", "green"),
    "significant-progress": ("Significant progress", "yellow"),
    "little-known": ("Little known", "red"),
    "nothing-known": ("Nothing known", "white"),
    "unassessed": ("Not yet assessed", "none"),
}

def dot(status):
    label, color = STATUSES[status]
    return f'<span class="dot {color}" title="{label}"><span class="sr-only">{label}</span></span>'


def preview_mark(record):
    return '<span class="preview-mark" title="Preview data, not a catalogue record">◇</span>' if record["preview"] else ""


def status_bar(statuses):
    counts = Counter(statuses)
    segments = "".join(f'<span class="{STATUSES[s][1]}" style="flex-grow:{counts[s]}" title="{counts[s]} {STATUSES[s][0].lower()}"></span>'
                       for s in STATUSES if counts[s])
    return f'<span class="status-bar" aria-hidden="true">{segments}</span>'


def site_header(current, root):
    """The same navigation for catalogue pages and the standalone proof viewer."""
    # every page is the index of its own folder, so links name the folder and the address shows no file name
    home = root or "./"
    links = [(f"{root}catalogue/", "Catalogue", "catalogue"), (f"{root}results/", "Results", "results"),
             (f"{root}algorithms/", "Algorithms", "algorithms"), (f"{root}resources/", "Resources", "resources"),
             (f"{root}about/", "About", "about")]
    marker = ' aria-current="page"'
    nav = "".join(f'<a href="{href}"{marker if key == current else ""}>{label}</a>' for href, label, key in links)
    return f'<header class="site-header"><a class="brand" href="{home}"><img src="{root}assets/opentanuki.png" alt="" width="36" height="36"><span class="brand-wordmark">Open TANUKI</span></a><nav class="site-nav" aria-label="Main">{nav}</nav></header>'


def page(title, body, current, preview, root="", head=""):
    """A complete page, where root is the path from the page back to the site root, such as ../../, and head holds
    extra elements for the document head, such as a page's own style rules. The site root holds the home page, the
    shared assets, and one folder for each section: catalogue, results, algorithms, resources, about, and graphs."""
    banner = ('<div class="preview-banner">Preview: entries marked ◇ summarize results from the research repositories and are not '
              'catalogue records yet, and their colors are derived from those results rather than assessed.</div>') if preview else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#101824">
<title>{escape(title)} | Open TANUKI</title>
<link rel="icon" href="{root}assets/opentanuki.png" type="image/png">
<link rel="stylesheet" href="{root}{SITE_CSS}">
{head}</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
{site_header(current, root)}
{banner}
<main id="main">
{body}
</main>
<footer class="site-footer">
<div class="footer-brand"><span class="brand-wordmark">Open TANUKI</span>{SLOGAN}</div>
<nav aria-label="Footer"><a href="{root}catalogue/">Catalogue</a><a href="{root}resources/">Resources</a><a href="{root}about/">About</a><a href="https://github.com/orgs/opentanuki/repositories">GitHub</a></nav>
<span class="footer-license">Content CC BY 4.0 · code MIT</span>
</footer>
</body>
</html>
"""


