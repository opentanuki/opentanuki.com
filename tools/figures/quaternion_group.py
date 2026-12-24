"""The Cayley digraph of the quaternion group, drawn as an SVG in the site's colors."""

import math

# right multiplication in the quaternion group, on the labels 1, i, j, k and their negatives
_UNITS = {"1": (1, "1"), "i": (1, "i"), "j": (1, "j"), "k": (1, "k")}
_TABLE = {("i", "j"): (1, "k"), ("j", "k"): (1, "i"), ("k", "i"): (1, "j"),
          ("j", "i"): (-1, "k"), ("k", "j"): (-1, "i"), ("i", "k"): (-1, "j")}


def _times(element, generator):
    sign, unit = (-1, element[1:]) if element.startswith("−") else (1, element)
    if unit == "1":
        product = (1, generator)
    elif unit == generator:
        product = (-1, "1")
    else:
        product = _TABLE[(unit, generator)]
    sign *= product[0]
    return ("" if sign > 0 else "−") + product[1]


def quaternion_group_svg(size=300):
    """Outer and inner circles carry the two cycles of i, and the cycles of j cross between them."""
    center, outer, inner = size / 2, size * 0.41, size * 0.20
    angle = {"1": -90, "i": 0, "−1": 90, "−i": 180, "k": -90, "−j": 0, "−k": 90, "j": 180}
    radius = {name: outer if name in ("1", "i", "−1", "−i") else inner for name in angle}
    position = {name: (center + radius[name] * math.cos(math.radians(a)), center + radius[name] * math.sin(math.radians(a)))
                for name, a in angle.items()}
    node = size * 0.047
    colors = {"i": "#aabceb", "j": "#e3ca91"}
    parts = [
        f'<svg class="cayley-graph" viewBox="0 0 {size} {size}" role="img" aria-labelledby="cayley-title">',
        '<title id="cayley-title">Cayley digraph of the quaternion unit group with generators i and j</title>',
        "<defs>" + "".join(
            f'<marker id="arrow-{g}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0,1 L10,5 L0,9 z" fill="{c}"/></marker>' for g, c in colors.items()) + "</defs>",
        f'<circle cx="{center}" cy="{center}" r="{outer}" fill="none" stroke="#35465b" stroke-width="0.6" stroke-dasharray="2 4"/>',
    ]
    for generator in ("j", "i"):
        for source in angle:
            target = _times(source, generator)
            (x1, y1), (x2, y2) = position[source], position[target]
            if generator == "i" and radius[source] == inner:
                # the inner cycle of i as straight chords, inside every edge of j
                length = math.hypot(x2 - x1, y2 - y1)
                ux, uy = (x2 - x1) / length, (y2 - y1) / length
                sx, sy = x1 + ux * node * 1.2, y1 + uy * node * 1.2
                tx, ty = x2 - ux * node * 1.25, y2 - uy * node * 1.25
                d = f"M{sx:.1f},{sy:.1f} L{tx:.1f},{ty:.1f}"
            elif generator == "i":
                # an arc along the circle that carries the cycle, ending outside the target node
                r = radius[source]
                a1, a2 = math.radians(angle[source]), math.radians(angle[target])
                turn = (a2 - a1) % (2 * math.pi)
                sweep = 1 if turn < math.pi else 0
                trim = node / r * 1.15
                b1, b2 = a1 + (trim if sweep else -trim), a2 - (trim if sweep else -trim)
                sx, sy = center + r * math.cos(b1), center + r * math.sin(b1)
                tx, ty = center + r * math.cos(b2), center + r * math.sin(b2)
                d = f"M{sx:.1f},{sy:.1f} A{r:.1f},{r:.1f} 0 0 {sweep} {tx:.1f},{ty:.1f}"
            else:
                # a gentle outward bow keeps these edges clear of the inner arcs
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                out = math.hypot(mx - center, my - center)
                cx, cy = mx + (mx - center) / out * size * 0.075, my + (my - center) / out * size * 0.075
                (dx1, dy1), (dx2, dy2) = (cx - x1, cy - y1), (x2 - cx, y2 - cy)
                l1, l2 = math.hypot(dx1, dy1), math.hypot(dx2, dy2)
                sx, sy = x1 + dx1 / l1 * node * 1.2, y1 + dy1 / l1 * node * 1.2
                tx, ty = x2 - dx2 / l2 * node * 1.25, y2 - dy2 / l2 * node * 1.25
                d = f"M{sx:.1f},{sy:.1f} Q{cx:.1f},{cy:.1f} {tx:.1f},{ty:.1f}"
            parts.append(f'<path d="{d}" fill="none" stroke="{colors[generator]}" stroke-width="1.6" '
                         f'stroke-opacity="0.9" marker-end="url(#arrow-{generator})"/>')
    for name, (x, y) in position.items():
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{node:.1f}" fill="#1b2636" stroke="#5f78a3" stroke-width="1.2"/>')
        parts.append(f'<text x="{x:.1f}" y="{y:.1f}" dy="0.35em" text-anchor="middle" font-family="Georgia, serif" '
                     f'font-style="{"normal" if name in ("1", "−1") else "italic"}" font-size="{size * 0.052:.1f}" fill="#e3eaf4">{name}</text>')
    parts.append("</svg>")
    return "".join(parts)


if __name__ == "__main__":
    print(quaternion_group_svg())
