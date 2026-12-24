"""Figures of part a of the algebras added for applications: the complex, dual, split-complex, bicomplex,
multicomplex, and hyper-dual numbers, and the split, bi-, dual, and hyperbolic quaternions. Each figure is drawn
with the primitives of ..draw, and its geometry follows the definitions in the catalogue records."""

import math

from ..registry import Figure
from ..draw import (ACCENT, GOLD, GREEN, INK, LABEL, LINE, LINE_STRONG, MUTED, PANEL, SMALL, STROKE, THIN, GUIDE, arrow,
                    arrowhead, circle, curved_arrow, label, line, node, path, polar, rect, svg)


def _axes(ox, oy, left, right, up, down, color=LINE_STRONG):
    """Two coordinate axes through (ox, oy) with arrowheads on the positive ends."""
    return [line(ox - left, oy, ox + right - 6, oy, color, THIN), arrowhead(ox + right, oy, 0, color, 8),
            line(ox, oy + down, ox, oy - up + 6, color, THIN), arrowhead(ox, oy - up, -math.pi / 2, color, 8)]


def _arc(cx, cy, r, a1, a2, color, width=STROKE, dash=None):
    """A circular arc from angle a1 to angle a2 in degrees, measured counterclockwise on the page."""
    x1, y1 = cx + r * math.cos(math.radians(a1)), cy - r * math.sin(math.radians(a1))
    x2, y2 = cx + r * math.cos(math.radians(a2)), cy - r * math.sin(math.radians(a2))
    large = 1 if abs(a2 - a1) > 180 else 0
    return path(f"M{x1:.1f},{y1:.1f} A{r:.1f},{r:.1f} 0 {large} 0 {x2:.1f},{y2:.1f}", color, width, dash=dash)


# ---------------------------------------------------------------- complex numbers

def complex_product():
    """z and w in the plane and their product zw, whose length is the product and whose angle is the sum."""
    ox, oy, unit = 62, 196, 118
    z, w = (0.92, 22), (1.2, 46)
    zw = (z[0] * w[0], z[1] + w[1])
    parts = _axes(ox, oy, 40, 226, 186, 14)
    parts.append(_arc(ox, oy, unit, 0, 90, LINE, GUIDE, dash="3 4"))
    parts.append(label(ox + unit, oy + 13, "1", SMALL, MUTED))
    parts.append(label(ox - 11, oy - unit, "i", SMALL, MUTED))
    for (r, a), color, radius in ((z, ACCENT, 34), (w, ACCENT, 48), (zw, GOLD, 62)):
        parts.append(_arc(ox, oy, radius, 0, a, color, THIN))
    for (r, a), name, color, offset in ((z, "z", ACCENT, (14, 4)), (w, "w", ACCENT, (12, -8)), (zw, "zw", GOLD, (-4, -14))):
        x, y = ox + r * unit * math.cos(math.radians(a)), oy - r * unit * math.sin(math.radians(a))
        parts.append(arrow(ox, oy, x, y, color, 2 if color == GOLD else STROKE, head=9))
        parts.append(label(x + offset[0], y + offset[1], name, LABEL, color))
    return svg("complex-product", 212, parts,
               "Two complex numbers z and w as arrows from the origin, and their product zw, whose angle is the sum of "
               "their angles")


# ---------------------------------------------------------------- dual numbers

def dual_tangent():
    """A curve, a point on it, and its tangent: the parts of f(a + epsilon)."""
    ox, oy = 34, 176

    def f(x):
        return 0.0032 * (x - 40) ** 2 + 0.25 * x + 6

    def df(x):
        return 0.0064 * (x - 40) + 0.25

    a = 150
    parts = _axes(ox, oy, 10, 250, 160, 10)
    curve = [(x, f(x)) for x in range(0, 220, 4)]
    parts.append(path("M" + " L".join(f"{ox + x:.1f},{oy - y:.1f}" for x, y in curve), ACCENT, 2))
    t0, t1 = a - 62, a + 62
    parts.append(line(ox + t0, oy - (f(a) + df(a) * (t0 - a)), ox + t1, oy - (f(a) + df(a) * (t1 - a)), GOLD, STROKE))
    px, py = ox + a, oy - f(a)
    parts.append(line(px, py, px, oy, LINE, GUIDE, dash="3 3"))
    parts.append(circle(px, py, 4.5, fill=GOLD, stroke=None))
    parts.append(label(px, oy + 12, "a", SMALL, INK))
    parts.append(label(ox + 30, oy - f(30) - 16, "f", LABEL, ACCENT))
    parts.append(label(px + 30, py + 30, "f′(a)", SMALL, GOLD, anchor="start"))
    parts.append(label(150, 214, "f(a + ε) = f(a) + f′(a) ε", LABEL, INK))
    return svg("dual-tangent", 230, parts,
               "A curve f, a point a, and the tangent at a, whose slope is the coefficient of epsilon in f(a + epsilon)")


# ---------------------------------------------------------------- split-complex numbers

def split_hyperbola():
    """The unit hyperbola a^2 - b^2 = 1, its conjugate, the null lines a = +b and a = -b, and a hyperbolic turn."""
    cx, cy, unit, span = 150, 118, 56, 104
    parts = _axes(cx, cy, span + 8, span + 12, span, span)
    for sign in (1, -1):
        parts.append(line(cx - span, cy + sign * span, cx + span, cy - sign * span, LINE_STRONG, THIN, dash="4 4"))
    top = math.asinh(span / unit * 0.96)
    steps = [top * (k / 30 - 1) * 1 for k in range(61)]
    for sx in (1, -1):
        pts = [(cx + sx * unit * math.cosh(t), cy - unit * math.sinh(t)) for t in steps]
        parts.append(path("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts), ACCENT, 2))
        pts = [(cx + unit * math.sinh(t), cy - sx * unit * math.cosh(t)) for t in steps]
        parts.append(path("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts), ACCENT, THIN, opacity=0.45))
    # a hyperbolic rotation moves 1 along its branch
    t1 = 0.8
    turn = [(cx + unit * 1.0 * math.cosh(t), cy - unit * math.sinh(t)) for t in [t1 * k / 20 for k in range(21)]]
    parts.append(path("M" + " L".join(f"{x + 9:.1f},{y:.1f}" for x, y in turn[1:-2]), GOLD, 2))
    (ax, ay), (bx, by) = turn[-3], turn[-2]
    parts.append(arrowhead(bx + 9, by, math.atan2(by - ay, bx - ax), GOLD, 9))
    parts.append(circle(cx + unit, cy, 4, fill=INK, stroke=None))
    parts.append(label(cx + unit - 10, cy + 12, "1", SMALL, INK))
    parts.append(circle(cx, cy - unit, 4, fill=INK, stroke=None))
    parts.append(label(cx - 11, cy - unit - 8, "j", SMALL, INK))
    return svg("split-hyperbola", 236, parts,
               "The unit hyperbola of the split-complex numbers, the null lines a = b and a = -b, and a hyperbolic "
               "rotation moving 1 along the hyperbola")


# ---------------------------------------------------------------- bicomplex and multicomplex numbers

UNIT_COLORS = [ACCENT, GOLD, GREEN]


def _cube(n):
    """The basis e_S of the multicomplex numbers with n units on the vertices of a square (n = 2) or a cube (n = 3)."""
    if n == 2:
        origin, steps = (84, 178), [(132, 0), (0, -132)]
        names = {0: "1", 1: "i_1", 2: "i_2", 3: "j"}
    else:
        origin, steps = (64, 196), [(128, 0), (0, -128), (56, -46)]
        names = {mask: "1" if mask == 0 else "e_{" + "".join(str(s + 1) for s in range(3) if mask >> s & 1) + "}"
                 for mask in range(8)}
    pos = {}
    for mask in range(2 ** n):
        x, y = origin
        for s in range(n):
            if mask >> s & 1:
                x, y = x + steps[s][0], y + steps[s][1]
        pos[mask] = (x, y)
    parts = []
    for mask in range(2 ** n):
        for s in range(n):
            if not mask >> s & 1:
                (x1, y1), (x2, y2) = pos[mask], pos[mask | 1 << s]
                parts.append(arrow(x1, y1, x2, y2, UNIT_COLORS[s], STROKE, start_gap=19, end_gap=20, head=8))
    for mask, (x, y) in pos.items():
        parts.append(node(x, y, names[mask], r=18, size=15 if n == 3 and len(names[mask]) > 5 else 16))
    return parts, pos


def bicomplex_square():
    parts, pos = _cube(2)
    parts += [label(150, 204, "i_1^2 = i_2^2 = −1,   j^2 = 1", SMALL, MUTED),
              label(150, 160, "× i_1", SMALL, ACCENT), label(60, 112, "× i_2", SMALL, GOLD, anchor="end")]
    return svg("bicomplex-square", 218, parts,
               "The bicomplex basis 1, i1, i2, j on a square, with multiplication by i1 along the horizontal edges and "
               "by i2 along the vertical edges")


def multicomplex_cube():
    parts, pos = _cube(3)
    parts += [label(128, 214, "× i_1", SMALL, ACCENT), label(44, 132, "× i_2", SMALL, GOLD, anchor="end"),
              label(228, 196, "× i_3", SMALL, GREEN, anchor="start")]
    return svg("multicomplex-cube", 228, parts,
               "The basis of the multicomplex numbers with three units on the vertices of a cube, with multiplication "
               "by each unit along one direction of edges")


# ---------------------------------------------------------------- hyper-dual numbers

def hyper_dual_square():
    """The basis 1, e1, e2, e1e2 on a square, with the part of f(x + h1 e1 + h2 e2) carried by each."""
    origin, step = (78, 168), 142
    pos = {0: origin, 1: (origin[0] + step, origin[1]), 2: (origin[0], origin[1] - step + 30),
           3: (origin[0] + step, origin[1] - step + 30)}
    names = {0: "1", 1: "ε_1", 2: "ε_2", 3: "ε_1ε_2"}
    parts_of = {0: "f(x)", 1: "h_1 f′(x)", 2: "h_2 f′(x)", 3: "h_1h_2 f″(x)"}
    parts = []
    for a, b, color in ((0, 1, ACCENT), (2, 3, ACCENT), (0, 2, GOLD), (1, 3, GOLD)):
        (x1, y1), (x2, y2) = pos[a], pos[b]
        parts.append(arrow(x1, y1, x2, y2, color, STROKE, start_gap=24, end_gap=25, head=8))
    for k, (x, y) in pos.items():
        parts.append(node(x, y, names[k], r=22, size=15))
        below = y + 36 if k in (0, 1) else y - 36
        parts.append(label(x, below, parts_of[k], SMALL, GOLD if k == 3 else INK))
    parts += [label(150, pos[0][1] - 13, "× ε_1", SMALL, ACCENT), label(pos[0][0] - 28, 102, "× ε_2", SMALL, GOLD, anchor="end")]
    return svg("hyper-dual-square", 222, parts,
               "The hyper-dual basis 1, epsilon 1, epsilon 2, and their product on a square, labelled with the value, "
               "the two first-derivative terms, and the second-derivative term of f(x + h1 epsilon1 + h2 epsilon2)")


# ---------------------------------------------------------------- split quaternions

def split_quaternion_square():
    """The square with vertices (+-1, +-1): i turns it a quarter clockwise, j reflects it in the diagonal a = b,
    and k reflects it in the horizontal axis, as the matrices of the split quaternion units do."""
    cx, cy, h = 150, 116, 64
    corners = [(cx + h, cy - h), (cx + h, cy + h), (cx - h, cy + h), (cx - h, cy - h)]
    parts = [path("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in corners) + " Z", ACCENT, STROKE, fill=PANEL)]
    # j: the diagonal a = b, from the lower left to the upper right on the page
    parts.append(line(cx - h - 26, cy + h + 26, cx + h + 26, cy - h - 26, GOLD, STROKE, dash="6 4"))
    parts.append(label(cx + h + 34, cy - h - 30, "j", LABEL, GOLD))
    # k: the horizontal axis
    parts.append(line(cx - h - 34, cy, cx + h + 34, cy, GREEN, STROKE, dash="6 4"))
    parts.append(label(cx + h + 44, cy, "k", LABEL, GREEN))
    # i: a quarter turn clockwise about the centre
    r = 42
    turn = [(cx + r * math.cos(math.radians(a)), cy - r * math.sin(math.radians(a))) for a in range(165, 69, -4)]
    parts.append(path("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in turn[:-1]), INK, STROKE))
    (ax, ay), (bx, by) = turn[-3], turn[-1]
    parts.append(arrowhead(bx, by, math.atan2(by - ay, bx - ax), INK, 8))
    parts.append(label(cx - 22, cy - 20, "i", LABEL, INK))
    for (x, y) in corners:
        parts.append(circle(x, y, 4.5, fill=INK, stroke=None))
    return svg("split-quaternion-square", 236, parts,
               "A square turned by the unit i through a quarter turn and reflected by j in a diagonal and by k in the "
               "horizontal axis")


# ---------------------------------------------------------------- biquaternions

def biquaternion_matrix():
    """The complex 2 by 2 matrix of W + Xi + Yj + Zk, whose entries are complex numbers in the unit h."""
    top, bottom, left, right = 26, 150, 36, 264
    entries = {(0, 0): "W + hX", (0, 1): "Y + hZ", (1, 0): "−Y + hZ", (1, 1): "W − hX"}
    parts = [path(f"M{left},{top} Q{left - 20},{(top + bottom) / 2} {left},{bottom}", INK, 2),
             path(f"M{right},{top} Q{right + 20},{(top + bottom) / 2} {right},{bottom}", INK, 2)]
    for (r, c), text in entries.items():
        x, y = 92 + c * 116, 58 + r * 60
        color = GOLD if r == c else ACCENT
        parts.append(rect(x - 48, y - 19, 96, 38, fill=color, stroke=color, radius=8, fill_opacity=0.14))
        parts.append(label(x, y, text, LABEL, INK))
    parts.append(label(150, 176, "W, X, Y, Z ∈ ℂ,   h^2 = −1", SMALL, MUTED))
    return svg("biquaternion-matrix", 192, parts,
               "The biquaternion W + Xi + Yj + Zk as the complex matrix with rows W + hX, Y + hZ and -Y + hZ, W - hX")


# ---------------------------------------------------------------- dual quaternions

def rigid_motion():
    """A triangle, the same triangle turned about the origin by p, and that triangle translated by t."""
    ox, oy = 70, 176
    body = [(62, 4), (104, 18), (70, 34)]
    turn = math.radians(50)
    shift = (150, -6)

    def rotate(x, y):
        return x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn)

    turned = [rotate(x, y) for x, y in body]
    moved = [(x + shift[0], y + shift[1]) for x, y in turned]

    def page(x, y):
        return ox + x, oy - y

    def tri(points, color, opacity, dash=None):
        return path("M" + " L".join("{:.1f},{:.1f}".format(*page(x, y)) for x, y in points) + " Z", color, STROKE,
                    fill=color, fill_opacity=opacity, dash=dash)

    parts = _axes(ox, oy, 12, 222, 164, 8, LINE)
    parts += [tri(body, ACCENT, 0.22), tri(turned, ACCENT, 0.08, dash="4 3"), tri(moved, GOLD, 0.25)]
    # the angle of the turn, drawn close to the origin
    parts.append(_arc(ox, oy, 34, 12, 12 + 48, INK, STROKE))
    x, y = ox + 34 * math.cos(math.radians(64)), oy - 34 * math.sin(math.radians(64))
    parts.append(arrowhead(x, y, math.atan2(-math.cos(math.radians(64)), -math.sin(math.radians(64))), INK, 8))
    parts.append(label(ox + 38, oy - 36, "p", LABEL, INK))
    # the translation of the turned triangle
    cx, cy = (sum(v[0] for v in turned) / 3, sum(v[1] for v in turned) / 3)
    (x1, y1), (x2, y2) = page(cx, cy), page(cx + shift[0], cy + shift[1])
    parts.append(arrow(x1, y1, x2, y2, GOLD, STROKE, start_gap=10, end_gap=10, head=9))
    parts.append(label((x1 + x2) / 2, (y1 + y2) / 2 - 13, "t", LABEL, GOLD))
    parts.append(label(166, 204, "σ = p + ½ ε t p", LABEL, INK))
    return svg("rigid-motion", 220, parts,
               "A triangle turned about the origin by the unit quaternion p and then translated by the vector t, the "
               "rigid motion of the unit dual quaternion p + epsilon t p / 2")


# ---------------------------------------------------------------- hyperbolic quaternions

def hyperbolic_bracketing():
    """The units i, j, k on a circle, oriented by ij = k, jk = i, ki = j, and two bracketings of ijj that differ."""
    cx, cy, R = 150, 86, 58
    names = {"i": -90, "j": 30, "k": 150}
    parts = [circle(cx, cy, R, fill="none", stroke=ACCENT, width=STROKE)]
    for start, end in (("i", "j"), ("j", "k"), ("k", "i")):
        middle = names[start] + ((names[end] - names[start]) % 360) / 2
        x, y = polar(cx, cy, R, middle)
        tangent = math.radians(middle + 90)
        parts.append(arrowhead(x + 4 * math.cos(tangent), y + 4 * math.sin(tangent), tangent, ACCENT, 9))
    for name, angle in names.items():
        x, y = polar(cx, cy, R, angle)
        parts.append(node(x, y, name, r=16, size=17))
    parts.append(label(cx, cy, "i^2 = 1", SMALL, MUTED))
    parts.append(rect(28, 168, 116, 34, fill=GOLD, stroke=GOLD, radius=8, fill_opacity=0.12))
    parts.append(label(86, 185, "(ij)j = −i", LABEL, INK))
    parts.append(rect(156, 168, 116, 34, fill=ACCENT, stroke=ACCENT, radius=8, fill_opacity=0.12))
    parts.append(label(214, 185, "i(jj) = i", LABEL, INK))
    return svg("hyperbolic-bracketing", 214, parts,
               "The hyperbolic quaternion units on a circle oriented by ij = k, and the two bracketings of ijj, which "
               "give -i and i")


FIGURES = [
    Figure("complex-product", complex_product, "Multiplying complex numbers multiplies lengths and adds angles."),
    Figure("dual-tangent", dual_tangent, "Evaluating at $a + \\varepsilon$ gives the value and the slope."),
    Figure("split-hyperbola", split_hyperbola, "The unit hyperbola $a^2 - b^2 = 1$ and the null lines."),
    Figure("bicomplex-square", bicomplex_square, "The bicomplex basis, joined by multiplication by $i_1$ and $i_2$."),
    Figure("multicomplex-cube", multicomplex_cube, "The basis of $\\mathbb{C}_3(R)$, one edge direction per unit."),
    Figure("hyper-dual-square", hyper_dual_square, "The four parts of $f(x + h_1\\varepsilon_1 + h_2\\varepsilon_2)$."),
    Figure("split-quaternion-square", split_quaternion_square, "The units $i$, $j$, $k$ as a turn and two reflections."),
    Figure("biquaternion-matrix", biquaternion_matrix, "A biquaternion as a complex $2 \\times 2$ matrix."),
    Figure("rigid-motion", rigid_motion, "A unit dual quaternion rotates by $p$, then translates by $t$."),
    Figure("hyperbolic-bracketing", hyperbolic_bracketing, "Cyclic products of the units, and two bracketings of $ijj$."),
]

OBJECTS = {"complex-numbers": "complex-product", "dual-numbers": "dual-tangent",
           "split-complex-numbers": "split-hyperbola", "bicomplex-numbers": "bicomplex-square",
           "multicomplex-numbers": "multicomplex-cube", "hyper-dual-numbers": "hyper-dual-square",
           "split-quaternions": "split-quaternion-square", "biquaternions": "biquaternion-matrix",
           "dual-quaternions": "rigid-motion", "hyperbolic-quaternions": "hyperbolic-bracketing"}
