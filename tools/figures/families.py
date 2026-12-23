"""Figures of families and catalogue categories, each drawn from a small example computed from its definition."""

from itertools import product
import math

from .draw import (ACCENT, BG, GOLD, GREEN, INK, LABEL, LINE, LINE_STRONG, MUTED, NODE, PANEL, PANEL_STRONG, SMALL,
                  STROKE, THIN, GUIDE, arrow, arrowhead, circle, curved_arrow, label, line, node, note, path, polar, rect,
                  svg)


# ---------------------------------------------------------------- Lie algebras

def a2_roots():
    """The roots of sl_3, e_i - e_j for i != j, projected onto the plane orthogonal to (1, 1, 1)."""
    u = (1 / math.sqrt(2), -1 / math.sqrt(2), 0)
    v = (1 / math.sqrt(6), 1 / math.sqrt(6), -2 / math.sqrt(6))
    roots = {}
    for i in range(3):
        for j in range(3):
            if i != j:
                r = [0, 0, 0]
                r[i], r[j] = 1, -1
                roots[(i, j)] = (sum(a * b for a, b in zip(r, u)), sum(a * b for a, b in zip(r, v)))
    lengths = {round(math.hypot(*p), 9) for p in roots.values()}
    assert len(roots) == 6 and len(lengths) == 1
    return roots


def root_system_a2():
    roots = a2_roots()
    cx, cy, scale = 150, 124, 96 / math.sqrt(2)
    # the simple roots e1 - e2 and e2 - e3 and the highest root e1 - e3
    names = {(0, 1): "α_1", (1, 2): "α_2", (0, 2): "α_1 + α_2"}
    # rotate so that alpha_1 points right
    a1 = roots[(0, 1)]
    turn = -math.atan2(a1[1], a1[0])

    def place(p):
        x, y = p
        rx, ry = x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn)
        return cx + rx * scale, cy - ry * scale

    # alpha_2 should point up and to the left; mirror if the projection put it below
    if place(roots[(1, 2)])[1] > cy:
        mirror = True
    else:
        mirror = False
    parts = []
    tips = {}
    for key, p in roots.items():
        x, y = place(p)
        if mirror:
            y = 2 * cy - y
        tips[key] = (x, y)
    order = sorted(tips, key=lambda k: math.atan2(tips[k][1] - cy, tips[k][0] - cx))
    hexagon = " L".join(f"{tips[k][0]:.1f},{tips[k][1]:.1f}" for k in order)
    parts.append(path(f"M{hexagon} z", LINE, GUIDE, dash="2 4"))
    for key, (x, y) in tips.items():
        color = GOLD if key == (0, 2) else ACCENT if key in names else LINE_STRONG
        parts.append(arrow(cx, cy, x, y, color, 2 if key in names else STROKE, start_gap=3, head=10))
    for key, text in names.items():
        x, y = tips[key]
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy)
        lx, ly = x + dx / d * 20, y + dy / d * 16
        parts.append(label(lx, ly, text, LABEL, GOLD if key == (0, 2) else ACCENT))
    parts.append(circle(cx, cy, 3.5, fill=INK, stroke=None))
    return svg("root-system-figure", 250, parts, "The six roots of the root system A2, with the simple roots and the highest root")


def heisenberg_table():
    """The brackets of the basis x, y, z of the Heisenberg algebra, [x, y] = z and all others zero up to sign."""
    names = ["x", "y", "z"]
    brackets = {("x", "y"): "z", ("y", "x"): "−z"}
    cell, left, top = 54, 42, 16
    parts = []
    for r in range(4):
        for c in range(4):
            x, y = left + c * cell, top + r * cell * 0.78
            if r == 0 or c == 0:
                parts.append(rect(x, y, cell, cell * 0.78, fill=PANEL_STRONG, stroke=LINE, width=1))
                text = "[ , ]" if r == c == 0 else names[(c or r) - 1]
                parts.append(label(x + cell / 2, y + cell * 0.39, text, 17, GOLD))
            else:
                entry = brackets.get((names[r - 1], names[c - 1]), "0")
                fill = ACCENT if entry == "z" else GOLD if entry == "−z" else PANEL
                parts.append(rect(x, y, cell, cell * 0.78, fill=fill, stroke=LINE, width=1,
                                  fill_opacity=0.3 if fill != PANEL else None))
                parts.append(label(x + cell / 2, y + cell * 0.39, entry, 17, INK if entry != "0" else MUTED))
    return svg("heisenberg-figure", top * 2 + 4 * cell * 0.78, parts, "The bracket table of the Heisenberg algebra")


# ---------------------------------------------------------------- groups

def s3_cayley():
    """Right multiplication by the transpositions s_1 = (1 2) and s_2 = (2 3) on S_3 in one-line notation."""
    def times(perm, i):
        p = list(perm)
        p[i], p[i + 1] = p[i + 1], p[i]
        return tuple(p)

    cycle, current, generator = [], (1, 2, 3), 0
    while current not in cycle:
        cycle.append(current)
        current = times(current, generator)
        generator = 1 - generator
    assert len(cycle) == 6
    return cycle


def cayley_graph_s3():
    cycle = s3_cayley()
    cx, cy, R = 150, 116, 88
    parts = []
    for k, perm in enumerate(cycle):
        (x1, y1), (x2, y2) = polar(cx, cy, R, -90 + 60 * k), polar(cx, cy, R, -90 + 60 * (k + 1))
        color = ACCENT if k % 2 == 0 else GOLD
        parts.append(line(x1, y1, x2, y2, color, 2.2))
    for k, perm in enumerate(cycle):
        x, y = polar(cx, cy, R, -90 + 60 * k)
        parts.append(circle(x, y, 20, fill=PANEL, stroke=NODE))
        parts.append(label(x, y, "".join(map(str, perm)), 14, INK))
    parts += [line(100, 246, 124, 246, ACCENT, 2.2), label(130, 246, "s_1", SMALL, INK, anchor="start"),
              line(178, 246, 202, 246, GOLD, 2.2), label(208, 246, "s_2", SMALL, INK, anchor="start")]
    return svg("cayley-s3-figure", 260, parts,
               "The Cayley graph of the symmetric group S3 for the transpositions s1 and s2, a hexagon")


# ---------------------------------------------------------------- diagram, Hecke, and quiver algebras

def _tl_diagram(x0, y0, pitch, height, caps, through, color=ACCENT, loop_color=None):
    """A Temperley-Lieb diagram: caps join pairs of top points, cups join pairs of bottom points, and through strands
    join a top point to a bottom point."""
    parts = []
    xs = lambda k: x0 + k * pitch
    for a, b in caps.get("top", []):
        parts.append(path(f"M{xs(a)},{y0} C{xs(a)},{y0 + height * 0.42} {xs(b)},{y0 + height * 0.42} {xs(b)},{y0}",
                          color, 2))
    for a, b in caps.get("bottom", []):
        yb = y0 + height
        parts.append(path(f"M{xs(a)},{yb} C{xs(a)},{yb - height * 0.42} {xs(b)},{yb - height * 0.42} {xs(b)},{yb}",
                          color, 2))
    for a, b in through:
        parts.append(path(f"M{xs(a)},{y0} C{xs(a)},{y0 + height / 2} {xs(b)},{y0 + height / 2} {xs(b)},{y0 + height}",
                          color, 2))
    return "".join(parts)


def temperley_lieb():
    """e_1 e_1 = delta e_1 on three strands: stacking two copies of e_1 closes one loop."""
    pitch, h = 24, 46
    e1 = {"top": [(0, 1)], "bottom": [(0, 1)]}
    x0, top = 28, 24
    parts = [_tl_diagram(x0, top, pitch, h, e1, [(2, 2)]),
             _tl_diagram(x0, top + h, pitch, h, e1, [(2, 2)])]
    # the closed loop in the middle
    xm, ym = x0 + pitch / 2, top + h
    parts.append(path(f"M{x0},{ym} C{x0},{ym - h * 0.42} {x0 + pitch},{ym - h * 0.42} {x0 + pitch},{ym} "
                      f"C{x0 + pitch},{ym + h * 0.42} {x0},{ym + h * 0.42} {x0},{ym}", GOLD, 2.6))
    for k in range(3):
        for y in (top, top + h, top + 2 * h):
            parts.append(circle(x0 + k * pitch, y, 3.2, fill=INK if y != top + h else MUTED, stroke=None))
    parts.append(line(x0 - 12, top + h, x0 + 2 * pitch + 12, top + h, LINE, GUIDE, dash="2 4"))
    parts += [label(132, top + h, "=", 24, INK), label(162, top + h, "δ", 22, GOLD)]
    x1 = 196
    parts.append(_tl_diagram(x1, top + h / 2, pitch, h, e1, [(2, 2)]))
    for k in range(3):
        for y in (top + h / 2, top + 1.5 * h):
            parts.append(circle(x1 + k * pitch, y, 3.2, fill=INK, stroke=None))
    parts += [label(x0 + pitch, top + 2 * h + 22, "e_1e_1", SMALL, MUTED),
              label(x1 + pitch, top + 2 * h + 22, "e_1", SMALL, MUTED)]
    return svg("temperley-lieb-figure", top + 2 * h + 38, parts,
               "Two Temperley-Lieb diagrams e1 stacked, closing one loop, equal delta times e1")


def _split(p, t):
    """The two halves of a cubic Bezier curve p = (p0, p1, p2, p3) at the parameter t."""
    lerp = lambda a, b: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    p01, p12, p23 = lerp(p[0], p[1]), lerp(p[1], p[2]), lerp(p[2], p[3])
    p012, p123 = lerp(p01, p12), lerp(p12, p23)
    mid = lerp(p012, p123)
    return (p[0], p01, p012, mid), (mid, p123, p23, p[3])


def _cubic(p):
    return "M{:.1f},{:.1f} C{:.1f},{:.1f} {:.1f},{:.1f} {:.1f},{:.1f}".format(*[c for point in p for c in point])


def _braid(x0, y0, pitch, level, word, color=ACCENT):
    """A positive braid on three strands; the generator i crosses the strands in positions i and i + 1."""
    parts = []
    for step, i in enumerate(word):
        y = y0 + step * level
        for k in range(3):
            if k not in (i - 1, i):
                parts.append(line(x0 + k * pitch, y, x0 + k * pitch, y + level, color, 2))
        a, b = x0 + (i - 1) * pitch, x0 + i * pitch
        # the strand from the left passes over, and the other is broken where it passes under
        parts.append(path(_cubic(((a, y), (a, y + level / 2), (b, y + level / 2), (b, y + level))), color, 2))
        under = ((b, y), (b, y + level / 2), (a, y + level / 2), (a, y + level))
        first, rest = _split(under, 0.36)
        _, last = _split(rest, (0.64 - 0.36) / (1 - 0.36))
        parts.append(path(_cubic(first), color, 2))
        parts.append(path(_cubic(last), color, 2))
    return "".join(parts)


def braid_relation():
    pitch, level, top = 26, 42, 20
    parts = [_braid(44, top, pitch, level, [1, 2, 1]), label(150, top + 1.5 * level, "=", 24, INK),
             _braid(204, top, pitch, level, [2, 1, 2], GOLD),
             label(70, top + 3 * level + 20, "T_1T_2T_1", SMALL, MUTED),
             label(230, top + 3 * level + 20, "T_2T_1T_2", SMALL, MUTED)]
    return svg("braid-relation-figure", top + 3 * level + 36, parts,
               "The braid relation T1 T2 T1 = T2 T1 T2 drawn as two braids on three strands")


def preprojective_quiver():
    """The double quiver of type A_3: arrows a_i from i to i + 1 above and a_i* back below."""
    xs, y = (50, 150, 250), 96
    parts = []
    for i in range(2):
        x1, x2 = xs[i], xs[i + 1]
        parts.append(curved_arrow(x1 + 14, y - 8, (x1 + x2) / 2, y - 46, x2 - 14, y - 8, ACCENT, STROKE, head=8))
        parts.append(curved_arrow(x2 - 14, y + 8, (x1 + x2) / 2, y + 46, x1 + 14, y + 8, GOLD, STROKE, head=8))
        parts.append(label((x1 + x2) / 2, y - 40, f"a_{i + 1}", SMALL, ACCENT))
        parts.append(label((x1 + x2) / 2, y + 42, f"a_{i + 1}^*", SMALL, GOLD))
    for k, x in enumerate(xs):
        parts.append(node(x, y, str(k + 1), r=14, size=15))
    return svg("preprojective-quiver-figure", 170, parts, "The double quiver of type A3, with arrows a1, a2 and a1*, a2*")


# ---------------------------------------------------------------- semigroups, quandles, and schemes

def rook_compose(sigma, tau):
    """The composite (sigma tau)(x) := sigma(tau(x)) of partial bijections given as dictionaries."""
    return {x: sigma[tau[x]] for x in tau if tau[x] in sigma}


def rook_product():
    """Two rook diagrams on {1, 2, 3}: tau below, sigma above, and their composite sigma tau."""
    tau, sigma = {1: 2, 3: 3}, {2: 1, 1: 3}
    composite = rook_compose(sigma, tau)
    pitch, h, x0, y0 = 30, 50, 34, 26
    parts = []

    def diagram(mapping, xa, ybottom, color):
        out = []
        for a, b in mapping.items():
            out.append(line(xa + (a - 1) * pitch, ybottom, xa + (b - 1) * pitch, ybottom - h, color, 2.2, cap="round"))
        return "".join(out)

    parts.append(diagram(tau, x0, y0 + 2 * h, ACCENT))
    parts.append(diagram(sigma, x0, y0 + h, GOLD))
    for row in range(3):
        for k in range(3):
            parts.append(circle(x0 + k * pitch, y0 + row * h, 3.4, fill=INK if row != 1 else MUTED, stroke=None))
    parts.append(line(x0 - 12, y0 + h, x0 + 2 * pitch + 12, y0 + h, LINE, GUIDE, dash="2 4"))
    parts += [label(x0 + 2 * pitch + 22, y0 + 0.5 * h, "σ", LABEL, GOLD, anchor="start"),
              label(x0 + 2 * pitch + 22, y0 + 1.5 * h, "τ", LABEL, ACCENT, anchor="start"),
              label(158, y0 + h, "=", 24, INK)]
    x1 = 200
    for a, b in composite.items():
        parts.append(line(x1 + (a - 1) * pitch, y0 + 1.5 * h, x1 + (b - 1) * pitch, y0 + 0.5 * h, INK, 2.2, cap="round"))
    for row in (0.5, 1.5):
        for k in range(3):
            parts.append(circle(x1 + k * pitch, y0 + row * h, 3.4, fill=INK, stroke=None))
    parts.append(label(x1 + pitch, y0 + 1.5 * h + 26, "στ", SMALL, MUTED))
    return svg("rook-product-figure", y0 + 2 * h + 18, parts,
               "Two rook diagrams on three points stacked, and their composite")


def quandle_table():
    """The dihedral quandle of order 3, x * y := 2y - x mod 3, from the Alexander quandle with phi = -id."""
    colors = [ACCENT, GOLD, GREEN]
    cell, left, top = 52, 46, 16
    parts = []
    for r in range(4):
        for c in range(4):
            x, y = left + c * cell, top + r * cell * 0.8
            if r == 0 or c == 0:
                parts.append(rect(x, y, cell, cell * 0.8, fill=PANEL_STRONG, stroke=LINE, width=1))
                text = "∗" if r == c == 0 else str((c or r) - 1)
                parts.append(label(x + cell / 2, y + cell * 0.4, text, 24 if r == c == 0 else 17, GOLD))
            else:
                value = (2 * (c - 1) - (r - 1)) % 3
                parts.append(rect(x, y, cell, cell * 0.8, fill=colors[value], stroke=LINE, width=1, fill_opacity=0.35))
                parts.append(label(x + cell / 2, y + cell * 0.4, str(value), 17, INK))
    return svg("quandle-figure", top * 2 + 4 * cell * 0.8, parts,
               "The operation table of the dihedral quandle of order three")


def hamming_scheme():
    """The Hamming scheme H(3, 2): the distance between the words of length 3 over {0, 1}."""
    words = list(product((0, 1), repeat=3))
    colors = [(GOLD, 0.9), (ACCENT, 0.9), (GREEN, 0.75), (ACCENT, 0.28)]
    cell, x0, y0 = 26, 62, 14
    parts = []
    for i, u in enumerate(words):
        for j, v in enumerate(words):
            d = sum(a != b for a, b in zip(u, v))
            color, opacity = colors[d]
            parts.append(rect(x0 + j * cell + 1, y0 + i * cell + 1, cell - 2, cell - 2, fill=color, stroke=None,
                              radius=2.5, fill_opacity=opacity))
        word = "".join(map(str, u))
        parts.append(note(x0 - 6, y0 + (i + 0.5) * cell, word, size=11, anchor="end"))
    # the key gives the distance of each color
    key = y0 + 8 * cell + 20
    for d, (color, opacity) in enumerate(colors):
        x = 84 + d * 44
        parts.append(rect(x, key - 7, 14, 14, fill=color, stroke=None, radius=3, fill_opacity=opacity))
        parts.append(label(x + 21, key, str(d), SMALL, INK, anchor="start"))
    return svg("hamming-scheme-figure", key + 14, parts,
               "The eight words of length three over 0 and 1, with each pair colored by its Hamming distance")


def norton_weighting():
    """A weighting of the edges of K_5 with zero sum at every vertex: +1 on the pentagon, -1 on the pentagram."""
    cx, cy, R = 150, 122, 92
    position = {k: polar(cx, cy, R, -90 + 72 * k) for k in range(5)}
    weight = {}
    for a in range(5):
        for b in range(a + 1, 5):
            weight[(a, b)] = 1 if (b - a) % 5 in (1, 4) else -1
    for v in range(5):
        assert sum(w for e, w in weight.items() if v in e) == 0
    parts = []
    for (a, b), w in sorted(weight.items(), key=lambda kv: kv[1]):
        (x1, y1), (x2, y2) = position[a], position[b]
        parts.append(line(x1, y1, x2, y2, ACCENT if w > 0 else GOLD, 2.4 if w > 0 else 1.8))
    for k, (x, y) in position.items():
        parts.append(node(x, y, str(k + 1), r=13, size=14))
    key = 238
    parts += [line(70, key, 92, key, ACCENT, 2.4), label(98, key, "+1", SMALL, INK, anchor="start"),
              line(172, key, 194, key, GOLD, 1.8), label(200, key, "−1", SMALL, INK, anchor="start")]
    return svg("norton-figure", key + 14, parts,
               "A weighting of the edges of the complete graph on five vertices with zero sum at every vertex")


def fusion_law():
    """The fusion law of Jordan type eta on the eigenvalues 1, 0, eta."""
    values = ["1", "0", "η"]
    law = {("1", "1"): "1", ("1", "0"): "∅", ("1", "η"): "η", ("0", "0"): "0", ("0", "η"): "η", ("η", "η"): "1, 0"}
    cell, left, top = 54, 42, 16
    parts = []
    for r in range(4):
        for c in range(4):
            x, y = left + c * cell, top + r * cell * 0.78
            if r == 0 or c == 0:
                parts.append(rect(x, y, cell, cell * 0.78, fill=PANEL_STRONG, stroke=LINE, width=1))
                text = "∗" if r == c == 0 else values[(c or r) - 1]
                parts.append(label(x + cell / 2, y + cell * 0.39, text, 24 if r == c == 0 else 17, GOLD))
            else:
                a, b = values[r - 1], values[c - 1]
                entry = law.get((a, b)) or law[(b, a)]
                fill = GOLD if entry == "1, 0" else ACCENT if "η" in entry else PANEL
                parts.append(rect(x, y, cell, cell * 0.78, fill=fill, stroke=LINE, width=1,
                                  fill_opacity=0.3 if fill != PANEL else None))
                parts.append(label(x + cell / 2, y + cell * 0.39, entry, 16, MUTED if entry == "∅" else INK))
    return svg("fusion-law-figure", top * 2 + 4 * cell * 0.78, parts, "The fusion law of Jordan type eta")


def gametic():
    """e_i e_j := (e_i + e_j)/2 for three alleles: each cell is split between the colors of its two alleles."""
    colors = [ACCENT, GOLD, GREEN]
    cell, x0, y0 = 54, 88, 40
    parts = []
    for i in range(3):
        for j in range(3):
            x, y = x0 + j * cell + 2, y0 + i * cell + 2
            s = cell - 4
            if i == j:
                parts.append(rect(x, y, s, s, fill=colors[i], stroke=None, fill_opacity=0.75))
                continue
            parts.append(path(f"M{x},{y} L{x + s},{y} L{x},{y + s} z", None, fill=colors[i], fill_opacity=0.75))
            parts.append(path(f"M{x + s},{y} L{x + s},{y + s} L{x},{y + s} z", None, fill=colors[j], fill_opacity=0.75))
        parts.append(rect(x0 - 34, y0 + i * cell + cell / 2 - 7, 14, 14, fill=colors[i], stroke=None, radius=3,
                          fill_opacity=0.75))
        parts.append(label(x0 - 12, y0 + i * cell + cell / 2, f"e_{i + 1}", SMALL, INK, anchor="start"))
        parts.append(label(x0 + i * cell + cell / 2, y0 - 14, f"e_{i + 1}", SMALL, INK))
    return svg("gametic-figure", y0 + 3 * cell + 14, parts,
               "Products of three alleles in a gametic algebra, each an even mixture of its two factors")


# ---------------------------------------------------------------- nonassociative algebras

def bracketings(n):
    """All binary bracketings of n leaves, as nested pairs of leaf indices."""
    def build(lo, hi):
        if lo == hi:
            return [lo]
        return [(a, b) for k in range(lo, hi) for a in build(lo, k) for b in build(k + 1, hi)]
    return build(0, n - 1)


def _rotations(tree):
    """The trees reached from tree by one reassociation (xy)z -> x(yz) at some node."""
    if isinstance(tree, int):
        return []
    left, right = tree
    out = []
    if not isinstance(left, int):
        out.append((left[0], (left[1], right)))
    out += [(l, right) for l in _rotations(left)]
    out += [(left, r) for r in _rotations(right)]
    return out


def _word(tree, letters="abcd"):
    if isinstance(tree, int):
        return letters[tree]
    a, b = tree
    sa = _word(a, letters)
    sb = _word(b, letters)
    return (f"({sa})" if not isinstance(a, int) else sa) + (f"({sb})" if not isinstance(b, int) else sb)


def tamari_pentagon():
    """The five bracketings of four factors, joined by single reassociations: the Tamari pentagon."""
    trees = bracketings(4)
    assert len(trees) == 5
    edges = {(a, b) for a in trees for b in _rotations(a)}
    assert len(edges) == 5
    # walk around the pentagon from the left-nested bracketing
    start = next(t for t in trees if t == (((0, 1), 2), 3))
    order, current = [start], start
    neighbours = lambda t: {b for a, b in edges if a == t} | {a for a, b in edges if b == t}
    while len(order) < 5:
        current = next(t for t in sorted(neighbours(current), key=str) if t not in order)
        order.append(current)
    return order, edges


def bracketing_pentagon():
    order, edges = tamari_pentagon()
    cx, cy, R = 150, 120, 92
    angles = [-90, -18, 54, 126, 198]
    position = {t: polar(cx, cy, R, a) for t, a in zip(order, angles)}
    parts = []
    for a, b in edges:
        (x1, y1), (x2, y2) = position[a], position[b]
        parts.append(arrow(x1, y1, x2, y2, ACCENT, STROKE, start_gap=30, end_gap=30, head=8))
    for t, (x, y) in position.items():
        parts.append(rect(x - 36, y - 13, 72, 26, fill=PANEL, stroke=NODE, width=THIN, radius=13))
        parts.append(label(x, y, _word(t), 14.5, INK))
    return svg("tamari-figure", 236, parts,
               "The five bracketings of a product of four factors, joined by single reassociations")


def jordan_cone():
    """The cone of squares of the 2 by 2 real symmetric matrices, ac >= b^2 with a, c >= 0."""
    apex, top, rx, ry = (150, 206), 62, 92, 24
    parts = [path(f"M{apex[0] - rx},{top} L{apex[0]},{apex[1]} L{apex[0] + rx},{top}", None, fill=ACCENT,
                  fill_opacity=0.12),
             line(apex[0] - rx, top, *apex, ACCENT, STROKE), line(apex[0] + rx, top, *apex, ACCENT, STROKE),
             path(f"M{apex[0] - rx},{top} A{rx},{ry} 0 0 0 {apex[0] + rx},{top}", ACCENT, STROKE),
             path(f"M{apex[0] - rx},{top} A{rx},{ry} 0 0 1 {apex[0] + rx},{top}", ACCENT, THIN, dash="3 4"),
             line(apex[0], apex[1] + 8, apex[0], top - 40, LINE_STRONG, THIN, dash="2 4"),
             circle(*apex, 3.5, fill=INK, stroke=None), label(apex[0] + 14, apex[1] + 4, "0", SMALL, MUTED),
             circle(apex[0], top - 30, 3.5, fill=GOLD, stroke=None), label(apex[0] + 14, top - 30, "I", LABEL, GOLD),
             label(apex[0], 130, "ac ≥ b^2", LABEL, INK)]
    return svg("jordan-cone-figure", 224, parts,
               "The cone of positive semidefinite 2 by 2 symmetric matrices, the squares of their Jordan algebra")


def super_parity(symbol):
    """Parities add under the product of a superalgebra: even with even and odd with odd give even."""
    names = ["even", "odd"]
    cell, left, top = 66, 51, 18
    colors = [ACCENT, GOLD]
    parts = []
    for r in range(3):
        for c in range(3):
            x, y = left + c * cell, top + r * cell * 0.66
            if r == 0 and c == 0:
                parts.append(rect(x, y, cell, cell * 0.66, fill=PANEL_STRONG, stroke=LINE, width=1))
                parts.append(label(x + cell / 2, y + cell * 0.33, symbol, 18 if len(symbol) > 1 else 30, GOLD))
            elif r == 0 or c == 0:
                parts.append(rect(x, y, cell, cell * 0.66, fill=PANEL_STRONG, stroke=LINE, width=1))
                parts.append(note(x + cell / 2, y + cell * 0.33, names[(c or r) - 1], size=14, color=GOLD))
            else:
                parity = (r - 1 + c - 1) % 2
                parts.append(rect(x, y, cell, cell * 0.66, fill=colors[parity], stroke=LINE, width=1, fill_opacity=0.3))
                parts.append(note(x + cell / 2, y + cell * 0.33, names[parity], size=14, color=INK))
    return svg("parity-figure", top * 2 + 3 * cell * 0.66, parts, "The parities of products in a superalgebra")


def _rooted_tree(x, y, edges, highlight=(), spacing=22, level=26):
    """A rooted tree drawn upwards from its root at (x, y); edges maps each vertex to its children in order."""
    position = {0: (x, y)}

    def width(v):
        kids = edges.get(v, [])
        return max(1, sum(width(k) for k in kids))

    def place(v):
        kids = edges.get(v, [])
        total = sum(width(k) for k in kids)
        left = position[v][0] - spacing * (total - 1) / 2
        for k in kids:
            w = width(k)
            position[k] = (left + spacing * (w - 1) / 2, position[v][1] - level)
            left += spacing * w
            place(k)

    place(0)
    parts = []
    for v, kids in edges.items():
        for k in kids:
            parts.append(line(*position[v], *position[k], GOLD if k in highlight else LINE_STRONG, 2))
    for v, (px, py) in position.items():
        color = GOLD if v in highlight else ACCENT
        parts.append(circle(px, py, 5.5 if v else 6.5, fill=color, stroke=INK if v == 0 else None, width=1))
    return "".join(parts)


def pre_lie_grafting():
    """The single vertex grafted onto each vertex of the tree with two vertices: the cherry plus the ladder."""
    base = 72
    parts = [_rooted_tree(34, base, {}, highlight=(0,)), label(64, base - 14, "↷", 20, INK),
             _rooted_tree(96, base, {0: [1]}), label(126, base - 14, "=", 20, INK),
             _rooted_tree(168, base, {0: [1, 2]}, highlight=(2,)), label(208, base - 14, "+", 20, INK),
             _rooted_tree(246, base, {0: [1], 1: [2]}, highlight=(2,))]
    return svg("pre-lie-figure", base + 18, parts,
               "A single vertex grafted onto each vertex of a two-vertex rooted tree, summing to two trees")


# ---------------------------------------------------------------- commutative and local algebras

def cyclic_shift():
    """Multiplication by x on the basis 1, x, ..., x^5 of R[x]/(x^6 - 1)."""
    cx, cy, R = 150, 120, 90
    names = ["1", "x", "x^2", "x^3", "x^4", "x^5"]
    position = [polar(cx, cy, R, -90 + 60 * k) for k in range(6)]
    parts = []
    for k in range(6):
        a1 = -90 + 60 * k
        color = GOLD if k == 5 else ACCENT
        (x1, y1), (x2, y2) = polar(cx, cy, R, a1 + 14), polar(cx, cy, R, a1 + 46)
        parts.append(path(f"M{x1:.1f},{y1:.1f} A{R},{R} 0 0 1 {x2:.1f},{y2:.1f}", color, STROKE))
        parts.append(arrowhead(x2, y2, math.radians(a1 + 46 + 90), color, 8))
    for (x, y), name in zip(position, names):
        parts.append(node(x, y, name, r=17, size=15))
    parts.append(label(cx, cy, "x^6 = 1", LABEL, GOLD))
    return svg("cyclic-shift-figure", 236, parts, "Multiplication by x permuting the basis of R[x]/(x^6 - 1) in a cycle")


def staircase(generators=((3, 0), (1, 2), (0, 4)), size=5):
    """The monomials x^a y^b outside the monomial ideal with the given generators."""
    return [(a, b) for a in range(size) for b in range(size)
            if not any(a >= ga and b >= gb for ga, gb in generators)]


def monomial_staircase():
    generators = ((3, 0), (1, 2), (0, 4))
    standard = set(staircase(generators))
    assert len(standard) == 8
    cell, x0, y0, n = 40, 54, 226, 5
    parts = []
    for a in range(n):
        for b in range(n):
            x, y = x0 + a * cell, y0 - (b + 1) * cell
            if (a, b) in standard:
                parts.append(rect(x + 2, y + 2, cell - 4, cell - 4, fill=ACCENT, stroke=None, radius=4,
                                  fill_opacity=0.9 if (a, b) == (0, 0) else 0.4))
                name = ("1" if a == b == 0 else ("x" if a else "") + (f"^{a}" if a > 1 else "")
                        + ("y" if b else "") + (f"^{b}" if b > 1 else ""))
                parts.append(label(x + cell / 2, y + cell / 2, name, 14, INK))
            else:
                parts.append(rect(x + 4, y + 4, cell - 8, cell - 8, fill="none", stroke=LINE_STRONG, width=GUIDE,
                                  radius=3, dash="2 3"))
    # the staircase along the boundary of the standard monomials
    steps = [(0, 4), (1, 4), (1, 2), (3, 2), (3, 0)]
    d = "M" + " L".join(f"{x0 + a * cell},{y0 - b * cell}" for a, b in steps)
    parts.append(path(d, GOLD, 2.2))
    for a, b in generators:
        parts.append(circle(x0 + a * cell + cell / 2, y0 - b * cell - cell / 2, 6, fill=GOLD, stroke=None))
    parts += [line(x0 - 4, y0, x0 + n * cell + 4, y0, LINE_STRONG, THIN), line(x0, y0 + 4, x0, y0 - n * cell - 4, LINE_STRONG, THIN),
              label(x0 + n * cell + 12, y0, "x", SMALL, MUTED), label(x0, y0 - n * cell - 12, "y", SMALL, MUTED)]
    return svg("staircase-figure", y0 + 16, parts,
               "The monomials outside the ideal generated by x cubed, x y squared, and y to the fourth, below a staircase")


def structure_cube(n):
    """The n^3 structure constants c_ij^k as an isometric cube of cells with axes i, j, k."""
    s = 108 / n
    ox, oy = 150, 132
    ex, ey, ez = (s * math.cos(math.radians(30)), s * math.sin(math.radians(30))), \
        (-s * math.cos(math.radians(30)), s * math.sin(math.radians(30))), (0, -s)

    def pt(i, j, k):
        return ox + i * ex[0] + j * ey[0] + k * ez[0], oy + i * ex[1] + j * ey[1] + k * ez[1]

    parts = []
    faces = [((GOLD, 0.35), lambda a, b: [pt(a, b, n), pt(a + 1, b, n), pt(a + 1, b + 1, n), pt(a, b + 1, n)]),
             ((ACCENT, 0.4), lambda a, b: [pt(n, a, b), pt(n, a + 1, b), pt(n, a + 1, b + 1), pt(n, a, b + 1)]),
             ((ACCENT, 0.22), lambda a, b: [pt(a, n, b), pt(a + 1, n, b), pt(a + 1, n, b + 1), pt(a, n, b + 1)])]
    for (color, opacity), corners in faces:
        for a in range(n):
            for b in range(n):
                d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in corners(a, b)) + " z"
                parts.append(path(d, BG, 1.4, fill=color, fill_opacity=opacity, join="round"))
    (x, y) = pt(n, 0, 0)
    parts.append(label(x + 14, y + 10, "i", LABEL, ACCENT))
    (x, y) = pt(0, n, 0)
    parts.append(label(x - 14, y + 10, "j", LABEL, ACCENT))
    (x, y) = pt(0, 0, n)
    parts.append(label(x - 2, y - 14, "k", LABEL, GOLD))
    return svg(f"structure-cube-{n}", 256, parts,
               f"A {n} by {n} by {n} cube of structure constants with axes i, j, and k")


def structured_matrices():
    """Upper triangular, symmetric, zero-diagonal skew-symmetric, and diagonal-plus-skew patterns on 4 by 4 matrices."""
    n, cell = 4, 15
    kinds = [("triangular", lambda i, j: "free" if i <= j else "zero"),
             ("symmetric", lambda i, j: "free" if i <= j else "copy"),
             ("skew", lambda i, j: "free" if i < j else "zero" if i == j else "negated"),
             ("diag + skew", lambda i, j: "free" if i <= j else "negated")]
    parts = []
    for k, (name, rule) in enumerate(kinds):
        x0 = 9 + k * 73
        y0 = 12
        for i in range(n):
            for j in range(n):
                kind = rule(i, j)
                x, y = x0 + j * cell, y0 + i * cell
                if kind == "free":
                    parts.append(rect(x + 1, y + 1, cell - 2, cell - 2, fill=ACCENT, stroke=None, radius=2,
                                      fill_opacity=0.85))
                elif kind in ("copy", "negated"):
                    parts.append(rect(x + 1, y + 1, cell - 2, cell - 2, fill=GOLD, stroke=None, radius=2,
                                      fill_opacity=0.45))
                    if kind == "negated":
                        # the entry is the negative of its mirror image
                        parts.append(line(x + 3.5, y + cell / 2, x + cell - 3.5, y + cell / 2, BG, 1.6))
                else:
                    parts.append(rect(x + 2.5, y + 2.5, cell - 5, cell - 5, fill="none", stroke=LINE_STRONG,
                                      width=GUIDE, radius=2, dash="2 2"))
        parts.append(note(x0 + n * cell / 2, y0 + n * cell + 15, name, size=12))
    return svg("structured-matrices-figure", y0 + n * cell + 30, parts,
               "Four structured matrix patterns: independent entries, entries determined by them, and zeros")


def cw_tensor(q=2):
    """The support of the little Coppersmith-Winograd tensor, in slices c_0, ..., c_q of the output index."""
    support = set()
    for i in range(1, q + 1):
        support |= {(0, i, i), (i, 0, i), (i, i, 0)}
    assert len(support) == 3 * q
    n, cell = q + 1, 22
    parts = []
    for k in range(n):
        x0, y0 = 22 + k * (n * cell + 26), 40
        for i in range(n):
            for j in range(n):
                x, y = x0 + j * cell, y0 + i * cell
                if (i, j, k) in support:
                    parts.append(rect(x + 1.5, y + 1.5, cell - 3, cell - 3, fill=GOLD if k == 0 else ACCENT, stroke=None,
                                      radius=3, fill_opacity=0.85))
                else:
                    parts.append(rect(x + 3, y + 3, cell - 6, cell - 6, fill="none", stroke=LINE_STRONG, width=GUIDE,
                                      radius=2, dash="2 3"))
        parts.append(label(x0 + n * cell / 2, y0 + n * cell + 18, f"c_{k}", SMALL, MUTED))
    parts.append(label(10, 40 + n * cell / 2, "i", SMALL, MUTED))
    parts.append(label(22 + n * cell / 2, 26, "j", SMALL, MUTED))
    return svg("cw-tensor-figure", 40 + n * cell + 34, parts,
               "The support of the little Coppersmith-Winograd tensor for q = 2, in three slices")
