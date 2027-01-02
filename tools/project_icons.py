"""Shared inline artwork for the Results cards and the landing page."""

GROUPS = """<svg viewBox="0 0 106 68" aria-hidden="true">""" + "".join(
        f'<rect x="{4+12*x}" y="{4+12*y}" width="9" height="9" rx="1" fill="{color}"/>'
        for y, line in enumerate(["1      1", "12  2233", "12222233", "12222233", "  333333"])
        for x, color in enumerate({"1": "var(--heading)", "2": "var(--accent)", "3": "var(--teal)"}.get(c)
                                  for c in line) if color) + """</svg>"""

TENSORS = """<svg viewBox="0 0 106 68" aria-hidden="true" fill="none" stroke-width="1.6" stroke-linejoin="round">
<g stroke="var(--accent)" fill="var(--accent-soft)"><path d="M5 15 21 4 51 4 51 31 35 42 5 42Z"/>
<path d="M5 15H35V42M35 15 51 4"/></g>
<g stroke="var(--heading)" fill="#e3ca911a"><path d="M45 37 61 26 93 26 93 53 77 64 45 64Z"/>
<path d="M45 37H77V64M77 37 93 26"/></g></svg>"""

MATRICES = """<svg viewBox="0 0 106 68" aria-hidden="true" fill="none" stroke-width="1.6" stroke-linejoin="round">
<g stroke="var(--heading)" fill="#e3ca911a"><rect x="8" y="12" width="12" height="12"/><rect x="20" y="12" width="12" height="12"/>
<rect x="32" y="12" width="12" height="12"/><rect x="8" y="24" width="12" height="12"/><rect x="20" y="24" width="12" height="12"/>
<rect x="32" y="24" width="12" height="12"/><rect x="8" y="36" width="12" height="12"/><rect x="20" y="36" width="12" height="12"/>
<rect x="32" y="36" width="12" height="12"/></g>
<path d="M55 25 65 35M65 25 55 35" stroke="var(--line-strong)"/>
<g stroke="var(--accent)" fill="var(--accent-soft)"><rect x="74" y="12" width="24" height="36"/></g>
<path d="M74 24H98M74 36H98" stroke="var(--accent)"/></svg>"""

CAYLEY_DICKSON = """<svg viewBox="0 0 106 68" aria-hidden="true" fill="none" stroke-width="1.6" stroke-linecap="round">
<path d="M53 10 29 32M53 10 77 32M29 32 17 56M29 32 41 56M77 32 65 56M77 32 89 56" stroke="var(--line-strong)"/>
<g stroke="none"><circle cx="53" cy="10" r="4" fill="var(--heading)"/><circle cx="29" cy="32" r="3.4" fill="var(--accent)"/>
<circle cx="77" cy="32" r="3.4" fill="var(--accent)"/></g>
<g stroke="none" fill="var(--teal)"><circle cx="17" cy="56" r="2.8"/><circle cx="41" cy="56" r="2.8"/>
<circle cx="65" cy="56" r="2.8"/><circle cx="89" cy="56" r="2.8"/></g></svg>"""
