"""Zorn's vector matrix, drawn as an SVG in the site's colors: scalars on the diagonal, vectors off it."""

SCALAR, VECTOR, LINE, INK = "#e3ca91", "#aabceb", "#4a5f7a", "#e3eaf4"


def _letter(x, y, name, index=None, size=19):
    """An italic letter, with an optional numeric subscript."""
    sub = f'<tspan font-size="{size * 0.62:.1f}" font-style="normal" dy="{size * 0.28:.1f}">{index}</tspan>' if index else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" dominant-baseline="central" font-family="STIX Two Math, serif" '
            f'font-style="italic" font-size="{size}" fill="{INK}">{name}{sub}</text>')


def _scalar(x, y, name):
    return (f'<circle cx="{x}" cy="{y}" r="21" fill="{SCALAR}" fill-opacity="0.16" stroke="{SCALAR}" stroke-width="1.4"/>'
            + _letter(x, y, name, size=21))


def _vector(x, y, name):
    """Three coordinates side by side, as one entry of the matrix."""
    width, gap = 26, 3
    left = x - (3 * width + 2 * gap) / 2
    cells = []
    for i in range(3):
        cx = left + i * (width + gap)
        cells.append(f'<rect x="{cx:.1f}" y="{y - 15}" width="{width}" height="30" rx="5" fill="{VECTOR}" fill-opacity="0.14" '
                     f'stroke="{VECTOR}" stroke-width="1.4"/>' + _letter(cx + width / 2, y - 2, name, i + 1, size=16))
    return "".join(cells)


def zorn_svg(width=280, height=190):
    """The vector matrix with entries a, u, v, and b, between large parentheses."""
    top, bottom = 22, 152
    rows = (60, 116)
    columns = (86, 198)
    parts = [
        f'<svg class="zorn-matrix" viewBox="0 0 {width} {height}" role="img" aria-labelledby="zorn-title">',
        '<title id="zorn-title">A vector matrix with scalars a and b on the diagonal and vectors u and v off it</title>',
        # parentheses drawn as quadratic arcs
        f'<path d="M34,{top} Q12,{(top + bottom) / 2} 34,{bottom}" fill="none" stroke="{INK}" stroke-width="2"/>',
        f'<path d="M{width - 34},{top} Q{width - 12},{(top + bottom) / 2} {width - 34},{bottom}" fill="none" stroke="{INK}" stroke-width="2"/>',
        f'<line x1="{(columns[0] + columns[1]) / 2 - 6}" y1="{top + 8}" x2="{(columns[0] + columns[1]) / 2 - 6}" y2="{bottom - 8}" '
        f'stroke="{LINE}" stroke-width="0.8" stroke-dasharray="2 4"/>',
        f'<line x1="44" y1="{(rows[0] + rows[1]) / 2}" x2="{width - 44}" y2="{(rows[0] + rows[1]) / 2}" '
        f'stroke="{LINE}" stroke-width="0.8" stroke-dasharray="2 4"/>',
        _scalar(columns[0], rows[0], "a"),
        _vector(columns[1], rows[0], "u"),
        _vector(columns[0], rows[1], "v"),
        _scalar(columns[1], rows[1], "b"),
        # a key below the matrix in the same colors
        f'<circle cx="64" cy="{height - 16}" r="6" fill="{SCALAR}" fill-opacity="0.16" stroke="{SCALAR}" stroke-width="1.2"/>',
        f'<text x="76" y="{height - 16}" dominant-baseline="central" font-family="STIX Two Math, serif" font-size="14" fill="{INK}">'
        f'<tspan font-style="italic">a</tspan>, <tspan font-style="italic">b</tspan> ∈ <tspan font-style="italic">F</tspan></text>',
        f'<rect x="148" y="{height - 23}" width="13" height="14" rx="3" fill="{VECTOR}" fill-opacity="0.14" stroke="{VECTOR}" stroke-width="1.2"/>',
        f'<text x="168" y="{height - 16}" dominant-baseline="central" font-family="STIX Two Math, serif" font-size="14" fill="{INK}">'
        f'<tspan font-style="italic">u</tspan>, <tspan font-style="italic">v</tspan> ∈ <tspan font-style="italic">F</tspan>'
        f'<tspan font-size="10" dy="-5">3</tspan></text>',
        "</svg>",
    ]
    return "".join(parts)
