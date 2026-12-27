"""The Resources directory. Each card links directly to its GitHub destination."""

from html import escape

from layout import page


CARDS = (
    ("Contributing", "Learn how to add a result, algorithm, or implementation to the database.",
     "https://github.com/opentanuki/database/blob/main/docs/catalogue.md",
     """<path d="M15 14v36M15 40c0-15 30-5 30-21v-5"/>
     <circle cx="15" cy="12" r="5" fill="var(--panel)"/>
     <circle cx="15" cy="50" r="5" fill="var(--heading)" stroke="var(--heading)"/>
     <circle cx="45" cy="13" r="6" fill="var(--panel)" stroke="var(--green)"/>
     <circle cx="45" cy="45" r="11" fill="var(--accent-soft)" stroke="var(--green)"/>
     <path d="M40 45h10m-5-5v10" stroke="var(--green)"/>"""),
    ("Documentation", "Use the Open TANUKI API to look up objects, maps, and complexity bounds.",
     "https://github.com/opentanuki/api/blob/main/SPECIFICATION.md",
     """<path d="M5 16q14-4 27 3 13-7 27-3v36q-14-4-27 2-13-6-27-2z" fill="var(--accent-soft)"/>
     <path d="M32 51Q21 43 9 46V10q13-2 23 5 10-7 23-5v36q-12-3-23 5V15" fill="var(--panel)"/>
     <path d="M15 20q6 0 11 3m-11 4q6 0 11 3m-11 4q6 0 9 2M38 30q5-3 11-3m-11 10q5-3 11-3" stroke-width="1.7"/>
     <path d="M41 11v12l4-3 4 2V10z" fill="var(--heading)" stroke="var(--heading)" stroke-width="1"/>"""),
    ("Verification", "Explore the Lean proofs and tools that check catalogue results.",
     "https://github.com/opentanuki/lean-proofs",
     """<path d="M9 13l12 15 11-15 12 15 11-15M21 28l11 17 12-17"/>
     <g fill="var(--panel)"><circle cx="9" cy="12" r="4"/><circle cx="55" cy="12" r="4"/>
     <circle cx="21" cy="28" r="4"/><circle cx="44" cy="28" r="4"/></g>
     <circle cx="32" cy="12" r="4" stroke="var(--heading)" fill="var(--heading)"/>
     <circle cx="32" cy="46" r="12" stroke="var(--green)" fill="var(--panel)"/>
     <path d="M26 46l4 4 8-9" stroke="var(--green)" stroke-width="3"/>"""),
    ("Source code", "Browse the database, software, and research repositories on GitHub.",
     "https://github.com/orgs/opentanuki/repositories",
     """<rect x="5" y="10" width="54" height="44" rx="6" fill="var(--accent-soft)"/>
     <path d="M5 22h54"/>
     <g stroke="none"><circle cx="12" cy="16" r="1.8" fill="var(--heading)"/>
     <circle cx="18" cy="16" r="1.8" fill="var(--green)"/><circle cx="24" cy="16" r="1.8" fill="currentColor"/></g>
     <path d="M23 31l-8 7 8 7m18-14 8 7-8 7"/>
     <path d="M35 28l-6 20" stroke="var(--heading)"/>"""),
    ("Licensing and attribution", "Learn how to reuse, share, and credit Open TANUKI content and code.",
     "https://github.com/opentanuki/database/blob/main/README.md#licensing",
     """<path d="M32 8v43m-12 4h24m-19-1 7-6 7 6M9 19l23-4 23 4"/>
     <path d="M5 38l9-20 9 20m18 0 9-20 9 20" stroke-width="1.6"/>
     <path d="M4 38h20a11 11 0 0 1-20 0zM40 38h20a11 11 0 0 1-20 0z" fill="var(--accent-soft)"/>
     <circle cx="32" cy="15" r="4" fill="var(--heading)" stroke="var(--heading)"/>"""),
)


def resources_page():
    cards = "".join(
        f'<li><a class="catalogue-card resource-card" href="{escape(url)}">'
        f'<svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="2.3" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{drawing}</svg>'
        f'<div><h2>{escape(title)}</h2><p>{escape(description)}</p></div>'
        '<span aria-hidden="true">↗</span></a></li>'
        for title, description, url, drawing in CARDS)
    body = f'<section class="hero"><h1>Resources</h1></section><ul class="resource-list">{cards}</ul>'
    return page("Resources", body, "resources", False, root="../")
