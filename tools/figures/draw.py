"""Drawing primitives shared by the figures: the site palette, math labels, nodes, and arrows.

Every figure is an SVG with a viewBox 300 units wide, shown at most 240 pixels wide, so that one
unit is about 0.8 pixels and the line weights and label sizes below read the same in every figure.
"""

from html import escape
import math

# the site palette
BG, PANEL, PANEL_STRONG = "#101824", "#1b2636", "#212e41"
LINE, LINE_STRONG, NODE = "#35465b", "#4a5f7a", "#5f78a3"
INK, MUTED, ACCENT, GOLD, GREEN = "#e3eaf4", "#a3b0c2", "#aabceb", "#e3ca91", "#8fc7a0"

MATH_FONT = "STIX Two Math, Georgia, serif"
SANS_FONT = "Inter, Segoe UI, Noto Sans, sans-serif"

WIDTH = 300
# label sizes and line weights in viewBox units
LABEL, SMALL, NOTE = 16, 13.5, 12
STROKE, THIN, GUIDE = 1.6, 1.2, 0.8
NODE_RADIUS = 14


def italic(character):
    """The mathematical italic form of a Latin or Greek letter, as KaTeX sets single-letter variables."""
    if character == "h":
        return "ℎ"
    if "a" <= character <= "z":
        return chr(0x1D44E + ord(character) - ord("a"))
    if "A" <= character <= "Z":
        return chr(0x1D434 + ord(character) - ord("A"))
    if "α" <= character <= "ω":
        return chr(0x1D6FC + ord(character) - 0x03B1)
    return character


def _runs(spec, scale=1.0, offset=0.0):
    """Split a label such as e_{12} or x^{q^2} into (text, scale, offset, upright) runs.

    The scale is relative to the base size, and the offset is the baseline shift in units of the base size."""
    runs, j = [], 0
    while j < len(spec):
        c = spec[j]
        if c in "_^":
            if spec.startswith("\\rm{", j + 1):
                end = spec.index("}", j + 1)
                inner, j = spec[j + 1:end + 1], end + 1
            elif spec[j + 1] == "{":
                depth, k = 1, j + 2
                while depth:
                    depth += {"{": 1, "}": -1}.get(spec[k], 0)
                    k += 1
                inner, j = spec[j + 2:k - 1], k
            else:
                inner, j = spec[j + 1], j + 2
            # superscripts rise and subscripts drop by a share of the current size
            shift = -0.4 * scale if c == "^" else 0.24 * scale
            runs += _runs(inner, scale * 0.7, offset + shift)
        elif spec.startswith("\\rm{", j):
            end = spec.index("}", j)
            runs.append((spec[j + 4:end], scale, offset, True))
            j = end + 1
        elif spec.startswith("\\bar{", j):
            end = spec.index("}", j)
            runs.append(("".join(italic(ch) + "\u0305" for ch in spec[j + 5:end]), scale, offset, True))
            j = end + 1
        else:
            runs.append((c, scale, offset, False))
            j += 1
    return runs


def label(x, y, spec, size=LABEL, color=INK, anchor="middle", weight=None):
    """A math label centred vertically on y: letters in italic, digits and signs upright, _ and ^ for sub- and superscripts.

    \\rm{...} keeps a word upright, as in \\rm{tr}, and \\bar{x} puts a bar over its letters."""
    # neighbouring runs at the same size and height share one tspan
    merged = []
    for text, scale, offset, upright in _runs(spec):
        glyphs = text if upright else "".join(italic(c) for c in text)
        if merged and merged[-1][1:] == (scale, offset):
            merged[-1] = (merged[-1][0] + glyphs, scale, offset)
        else:
            merged.append((glyphs, scale, offset))
    parts, current = [], 0.0
    for glyphs, scale, offset in merged:
        # a space in math is a no-break space, which SVG text neither collapses nor drops
        glyphs = glyphs.replace(" ", "\u00a0")
        dy = (offset - current) * size
        current = offset
        attrs = f' font-size="{size * scale:.1f}"' if scale != 1 else ""
        attrs += f' dy="{dy:.1f}"' if abs(dy) > 0.01 else ""
        parts.append(f"<tspan{attrs}>{escape(glyphs)}</tspan>" if attrs else escape(glyphs))
    bold = f' font-weight="{weight}"' if weight else ""
    return (f'<text x="{x:.1f}" y="{y + 0.33 * size:.1f}" text-anchor="{anchor}" font-family="{MATH_FONT}" '
            f'font-size="{size}" fill="{color}"{bold}>{"".join(parts)}</text>')


def note(x, y, text, size=NOTE, color=MUTED, anchor="middle", italic_style=False):
    """A short annotation in the sans-serif face, centred vertically on y."""
    style = ' font-style="italic"' if italic_style else ""
    return (f'<text x="{x:.1f}" y="{y + 0.34 * size:.1f}" text-anchor="{anchor}" font-family="{SANS_FONT}" '
            f'font-size="{size}" fill="{color}"{style}>{escape(text)}</text>')


def line(x1, y1, x2, y2, color=LINE_STRONG, width=STROKE, dash=None, opacity=None, cap=None):
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    extra += f' stroke-opacity="{opacity}"' if opacity is not None else ""
    extra += f' stroke-linecap="{cap}"' if cap else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}"{extra}/>'


def path(d, color=LINE_STRONG, width=STROKE, fill="none", dash=None, opacity=None, fill_opacity=None, join=None):
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    extra += f' stroke-opacity="{opacity}"' if opacity is not None else ""
    extra += f' fill-opacity="{fill_opacity}"' if fill_opacity is not None else ""
    extra += f' stroke-linejoin="{join}"' if join else ""
    stroke = f' stroke="{color}" stroke-width="{width}"' if color else ""
    return f'<path d="{d}" fill="{fill}"{stroke}{extra}/>'


def rect(x, y, w, h, fill=PANEL, stroke=LINE, width=THIN, radius=0, fill_opacity=None, dash=None):
    extra = f' rx="{radius}"' if radius else ""
    extra += f' fill-opacity="{fill_opacity}"' if fill_opacity is not None else ""
    extra += f' stroke-dasharray="{dash}"' if dash else ""
    stroke = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}"{stroke}{extra}/>'


def circle(x, y, r, fill=PANEL, stroke=NODE, width=THIN, fill_opacity=None, dash=None):
    extra = f' fill-opacity="{fill_opacity}"' if fill_opacity is not None else ""
    extra += f' stroke-dasharray="{dash}"' if dash else ""
    stroke = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}"{stroke}{extra}/>'


def node(x, y, spec, r=NODE_RADIUS, size=None, stroke=NODE, fill=PANEL, color=INK):
    """A labelled node, as in the Cayley graph of the quaternion group."""
    return circle(x, y, r, fill=fill, stroke=stroke) + label(x, y, spec, size or LABEL * r / NODE_RADIUS * 0.95, color=color)


def arrowhead(x, y, angle, color=ACCENT, size=7):
    """A filled arrowhead with its tip at (x, y), pointing in the direction angle (radians)."""
    back, half = size, size * 0.5
    bx, by = x - back * math.cos(angle), y - back * math.sin(angle)
    nx, ny = -math.sin(angle) * half, math.cos(angle) * half
    return f'<path d="M{x:.1f},{y:.1f} L{bx + nx:.1f},{by + ny:.1f} L{bx - nx:.1f},{by - ny:.1f} z" fill="{color}"/>'


def arrow(x1, y1, x2, y2, color=ACCENT, width=STROKE, start_gap=0, end_gap=0, head=7, dash=None):
    """A straight arrow from (x1, y1) to (x2, y2), shortened by the gaps at either end."""
    length = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    sx, sy = x1 + ux * start_gap, y1 + uy * start_gap
    tx, ty = x2 - ux * end_gap, y2 - uy * end_gap
    angle = math.atan2(uy, ux)
    # the shaft stops inside the head, so that the tip stays sharp
    return (line(sx, sy, tx - ux * head * 0.6, ty - uy * head * 0.6, color, width, dash=dash)
            + arrowhead(tx, ty, angle, color, head))


def curved_arrow(x1, y1, cx, cy, x2, y2, color=ACCENT, width=STROKE, head=7, start_gap=0, end_gap=0, dash=None):
    """A quadratic Bezier arrow from (x1, y1) to (x2, y2) through the control point (cx, cy)."""
    l1 = math.hypot(cx - x1, cy - y1)
    l2 = math.hypot(x2 - cx, y2 - cy)
    sx, sy = x1 + (cx - x1) / l1 * start_gap, y1 + (cy - y1) / l1 * start_gap
    tx, ty = x2 - (x2 - cx) / l2 * end_gap, y2 - (y2 - cy) / l2 * end_gap
    angle = math.atan2(ty - cy, tx - cx)
    ex, ey = tx - math.cos(angle) * head * 0.6, ty - math.sin(angle) * head * 0.6
    return (path(f"M{sx:.1f},{sy:.1f} Q{cx:.1f},{cy:.1f} {ex:.1f},{ey:.1f}", color, width, dash=dash)
            + arrowhead(tx, ty, angle, color, head))


def svg(name, height, parts, title, width=WIDTH, css="figure-svg"):
    """The finished SVG, with its title for assistive technology."""
    return (f'<svg class="{css} {name}" viewBox="0 0 {width} {height}" role="img">'
            f"<title>{escape(title)}</title>{''.join(parts)}</svg>")


def icon(parts, size=48):
    """A small decorative SVG for a category card."""
    return f'<svg class="category-icon" viewBox="0 0 {size} {size}" aria-hidden="true" focusable="false">{"".join(parts)}</svg>'


def grid(x, y, rows, columns, cell, fills, stroke=BG, width=0.8, radius=0):
    """A grid of square cells whose fills are given by fills(i, j), None for an empty cell."""
    out = []
    for i in range(rows):
        for j in range(columns):
            fill = fills(i, j)
            if fill:
                color, opacity = fill if isinstance(fill, tuple) else (fill, None)
                out.append(rect(x + j * cell, y + i * cell, cell, cell, fill=color, stroke=stroke, width=width,
                                radius=radius, fill_opacity=opacity))
    return "".join(out)


def polar(cx, cy, r, degrees):
    a = math.radians(degrees)
    return cx + r * math.cos(a), cy + r * math.sin(a)
