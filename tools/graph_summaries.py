"""Small, addressable statement indexes for hosts without the Lean-built graph viewers."""

from html import escape
import json
from urllib.parse import quote

import incremental
from layout import page
import pages


def render(slug, manifest, math):
    title = manifest["title"]
    url = f"https://github.com/opentanuki/proof-graphs/blob/main/graphs/{quote(slug)}/manifest.json"
    sections = ['<section class="hero"><a href="../">Proof graphs</a>',
                f'<h1>{pages.title_html(title, math)}</h1>',
                f'<p><a href="{url}">View the source manifest on GitHub</a></p></section>']
    for field, label, key, prefix in (("nodes", "Statements", "statement", "node-"),
                                      ("definitions", "Definitions", "declaration", "definition-")):
        entries = manifest.get(field, [])
        if not entries:
            continue
        sections.append(f'<section class="block"><h2>{label}</h2><ul class="all-list">')
        for entry in entries:
            name = entry.get("title") or entry["id"]
            declaration = escape(str(entry.get(key, "")))
            state = "Assumption" if entry.get("assumed") else str(entry.get("status", ""))
            sections.append(f'<li id="{prefix}{escape(entry["id"])}"><strong>{pages.title_html(name, math)}</strong>'
                            f'<span class="entry-meta">{escape(state)}</span>'
                            f'<p>{pages.title_html(entry.get("informal") or "", math)}</p>'
                            f'<code>{declaration}</code></li>')
        sections.append("</ul></section>")
    return page(title, "".join(sections), "graphs", False, root="../../")


def publish(graphs, out):
    # Leave proof-graphs/build untouched. An index is never evidence of a verified proof.
    math = pages.MathML()
    docs = {}
    for path in sorted((graphs / "graphs").glob("*/manifest.json")):
        slug = path.parent.name
        target = out / "graphs" / slug
        if target.is_symlink():
            target.unlink()
        docs[target / "index.html"] = render(slug, json.loads(path.read_bytes()), math)
    for formula in math.formulas:
        formula["fallback"] = True
    for path, html in math.finish(docs).items():
        incremental.write(path, html)
