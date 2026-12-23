"""Figures of the standard operations, one for each operation name, shared by every map of that operation."""

from itertools import permutations
import math

from .draw import (ACCENT, BG, GOLD, GREEN, INK, LABEL, LINE, LINE_STRONG, MUTED, NODE, PANEL, PANEL_STRONG, SMALL,
                   STROKE, THIN, GUIDE, arrow, arrowhead, circle, curved_arrow, label, line, node, note, path, polar,
                   rect, svg)


# ---------------------------------------------------------------- tables of basis products

def _table(fill, x0=75, y0=34, n=5, cell=30, outline=None):
    """An n by n table of cells, filled by fill(i, j) as (color, opacity) or None for an empty dashed cell."""
    parts = []
    for i in range(n):
        for j in range(n):
            x, y = x0 + j * cell, y0 + i * cell
            spec = fill(i, j)
            if spec is None:
                parts.append(rect(x + 3, y + 3, cell - 6, cell - 6, fill="none", stroke=LINE_STRONG, width=GUIDE,
                                  radius=3, dash="2 3"))
            else:
                color, opacity = spec
                parts.append(rect(x + 1.5, y + 1.5, cell - 3, cell - 3, fill=color, stroke=None, radius=3,
                                  fill_opacity=opacity))
    return "".join(parts)


def multiplication_table():
    """Every cell of the table holds the product of its row and column basis elements."""
    i, j = 1, 3
    x0, y0, cell = 64, 40, 30

    def fill(r, c):
        if (r, c) == (i, j):
            return GOLD, 0.9
        return ACCENT, 0.32 if r == i or c == j else 0.14

    parts = [_table(fill, x0, y0, cell=cell),
             label(x0 - 16, y0 + (i + 0.5) * cell, "e_i", SMALL, ACCENT),
             label(x0 + (j + 0.5) * cell, y0 - 15, "e_j", SMALL, ACCENT)]
    cx, cy = x0 + (j + 1) * cell, y0 + (i + 0.5) * cell
    parts.append(path(f"M{cx - 2},{cy} C{cx + 30},{cy} {cx + 30},{cy + 52} {cx + 44},{cy + 52}", GOLD, THIN))
    parts.append(label(cx + 48, cy + 52, "e_ie_j", SMALL, GOLD, anchor="start"))
    return svg("multiplication-table-figure", y0 + 5 * cell + 18, parts,
               "A table of basis products, with the product of the row element e_i and the column element e_j highlighted")


def squaring_table():
    """The diagonal holds the squares e_i e_i, and each cell above it stands for the sum with its mirror image."""
    x0, y0, cell = 75, 30, 30

    def fill(r, c):
        if r == c:
            return GOLD, 0.85
        return (ACCENT, 0.55) if r < c else None

    parts = [_table(fill, x0, y0, cell=cell)]
    # one mirrored cell folds onto its partner above the diagonal
    sx, sy = x0 + 1.5 * cell, y0 + 3.5 * cell
    tx, ty = x0 + 3.5 * cell, y0 + 1.5 * cell
    parts.append(curved_arrow(sx + 6, sy - 6, x0 + 3.4 * cell, y0 + 3.4 * cell, tx - 7, ty + 7, ACCENT, THIN, head=7))
    return svg("squaring-figure", y0 + 5 * cell + 30, parts,
               "The table of basis products folded along its diagonal: squares on the diagonal and symmetric sums above it")


def commutator_table():
    """The commutator vanishes on the diagonal and changes sign under reflection in it."""
    x0, y0, cell = 75, 30, 30

    def fill(r, c):
        if r == c:
            return None
        return (ACCENT, 0.6) if r < c else (GOLD, 0.6)

    parts = [_table(fill, x0, y0, cell=cell)]
    a, b = (1, 3), (3, 1)
    for (r, c), sign in ((a, "+"), (b, "−")):
        parts.append(label(x0 + (c + 0.5) * cell, y0 + (r + 0.5) * cell, sign, 17, BG, weight="bold"))
    return svg("commutator-figure", y0 + 5 * cell + 30, parts,
               "The table of commutators of basis elements: zero on the diagonal and of opposite signs across it")


# ---------------------------------------------------------------- bracketings

def _tree(leaves, shape, x0, y0, spread, depth, colors, inner_color=ACCENT, inner_shape="dot"):
    """A binary tree for a bracketing such as ((0, 1), 2), with its root at (x0, y0) and leaves below.

    Leaves are numbered left to right; the tree is drawn with leaves equally spaced."""
    def count(t):
        return 1 if isinstance(t, int) else count(t[0]) + count(t[1])

    total = count(shape)
    left = x0 - spread * (total - 1) / 2
    parts, edges = [], []

    def place(t, start, level):
        # returns the node position and the index of the next leaf
        if isinstance(t, int):
            return (left + spread * start, y0 + depth * 2.6), start + 1
        (lx, ly), mid = place(t[0], start, level + 1)
        (rx, ry), end = place(t[1], mid, level + 1)
        x, y = (lx + rx) / 2, y0 + depth * level
        if level == 0:
            x = x0
        edges.append(((x, y), (lx, ly)))
        edges.append(((x, y), (rx, ry)))
        inner.append((x, y))
        return (x, y), end

    inner = []
    place(shape, 0, 0)
    for (x1, y1), (x2, y2) in edges:
        parts.append(line(x1, y1, x2, y2, LINE_STRONG, STROKE, cap="round"))
    for x, y in inner:
        if inner_shape == "square":
            parts.append(rect(x - 4.5, y - 4.5, 9, 9, fill=inner_color, stroke=None, radius=1.5))
        else:
            parts.append(circle(x, y, 4.5, fill=inner_color, stroke=None))
    for k in range(total):
        x, y = left + spread * k, y0 + depth * 2.6
        parts.append(label(x, y + 13, leaves[k], LABEL, colors[k] if colors else INK))
    return "".join(parts)


def two_bracketings(sign):
    """(xy)z beside x(yz), joined by a minus sign for the associator or an equals sign for associativity."""
    parts = [_tree("xyz", ((0, 1), 2), 72, 26, 38, 30, None, ACCENT),
             _tree("xyz", (0, (1, 2)), 228, 26, 38, 30, None, GOLD),
             label(150, 74, sign, 26, INK),
             label(72, 150, "(xy)z", LABEL, ACCENT),
             label(228, 150, "x(yz)", LABEL, GOLD)]
    words = "minus" if sign == "−" else "equals"
    return svg("bracketings-figure", 166, parts, f"The bracketing (xy)z {words} the bracketing x(yz), drawn as binary trees")


def associator():
    return two_bracketings("−")


def associativity():
    return two_bracketings("=")


def jacobi():
    """The three cyclic rotations of [[x, y], z], whose sum is zero."""
    colors = {"x": ACCENT, "y": GOLD, "z": GREEN}
    parts = []
    for k, (cx, word) in enumerate(((46, "xyz"), (134, "yzx"), (222, "zxy"))):
        parts.append(_tree(word, ((0, 1), 2), cx, 30, 26, 26, [colors[c] for c in word], INK, "square"))
        if k:
            parts.append(label(cx - 44, 78, "+", 20, INK))
    parts.append(label(278, 78, "= 0", 18, INK))
    return svg("jacobi-figure", 140, parts, "The Jacobi identity: the three cyclic rotations of the bracket [[x, y], z] add up to zero")


# ---------------------------------------------------------------- involutions and norms

def _scalar_plane(extra, title, name, height=228):
    """The scalar line through 0 and 1 drawn horizontally, with x above it and its conjugate below."""
    ox, oy = 48, 114
    x, xbar = (ox + 92, oy - 66), (ox + 92, oy + 66)
    parts = [line(16, oy, 290, oy, LINE_STRONG, THIN),
             note(16, oy + 14, "scalars", anchor="start"),
             circle(ox, oy, 3, fill=INK, stroke=None),
             label(ox - 12, oy - 11, "0", SMALL, MUTED),
             line(x[0], x[1] + 10, xbar[0], xbar[1] - 10, LINE, GUIDE, dash="2 4"),
             arrow(ox, oy, *x, ACCENT, STROKE, start_gap=4, head=8),
             arrow(ox, oy, *xbar, ACCENT, STROKE, start_gap=4, head=8),
             label(x[0] + 4, x[1] - 12, "x", LABEL, ACCENT),
             label(xbar[0] + 4, xbar[1] + 14, "\\bar{x}", LABEL, ACCENT)]
    parts += extra(ox, oy, x, xbar)
    return svg(name, height, parts, title)


def conjugation():
    def extra(ox, oy, x, xbar):
        sx = ox + 2 * (x[0] - ox)
        return [line(x[0], x[1], sx, oy, LINE_STRONG, THIN, dash="3 3"),
                line(xbar[0], xbar[1], sx, oy, LINE_STRONG, THIN, dash="3 3"),
                arrow(ox, oy, sx, oy, GOLD, 2, start_gap=4, head=9),
                circle(sx, oy, 3.5, fill=GOLD, stroke=None),
                label(sx + 8, oy - 18, "x + \\bar{x}", LABEL, GOLD, anchor="start")]
    return _scalar_plane(extra, "An element x and its conjugate, whose sum lies on the line of scalars", "conjugation-figure")


def norm():
    def extra(ox, oy, x, xbar):
        px = ox + 214
        return [curved_arrow(x[0] + 8, x[1] + 2, px - 20, x[1] + 6, px - 3, oy - 9, GOLD, THIN, head=7, dash="3 3"),
                curved_arrow(xbar[0] + 8, xbar[1] - 2, px - 20, xbar[1] - 6, px - 3, oy + 9, GOLD, THIN, head=7, dash="3 3"),
                circle(px, oy, 5, fill=GOLD, stroke=None),
                label(px + 10, oy - 26, "x\\bar{x}", LABEL, GOLD)]
    return _scalar_plane(extra, "An element x and its conjugate, whose product is a scalar", "norm-figure")


def inverse():
    """The hyperbola t -> 1/t on the multiples of the identity, undefined at 0."""
    cx, cy, unit = 150, 118, 38
    parts = [line(18, cy, 284, cy, LINE_STRONG, THIN), line(cx, 12, cx, 224, LINE_STRONG, THIN),
             label(280, cy + 14, "t", SMALL, MUTED), label(cx - 22, 20, "t^{−1}", SMALL, MUTED)]
    for sign in (1, -1):
        points = []
        for k in range(61):
            t = 0.36 + k * (3.45 - 0.36) / 60
            points.append((cx + sign * t * unit, cy - sign * unit / t))
        parts.append(path("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points), ACCENT, 2))
    t = 2
    px, py = cx + t * unit, cy - unit / t
    parts += [line(px, py, px, cy, LINE, GUIDE, dash="2 4"), line(px, py, cx, py, LINE, GUIDE, dash="2 4"),
              circle(px, py, 4, fill=GOLD, stroke=None),
              circle(cx, cy, 5, fill=BG, stroke=GOLD, width=1.6)]
    return svg("inverse-figure", 236, parts, "The graph of t to 1/t, which has no value at t = 0")


def _matrix(x0, y0, n, cell, fill, labels=None, size=SMALL):
    """An n by n matrix of cells with optional entry labels, between thin brackets."""
    parts = [_table(fill, x0, y0, n, cell)]
    for (i, j), text in (labels or {}).items():
        parts.append(label(x0 + (j + 0.5) * cell, y0 + (i + 0.5) * cell, text, size, INK))
    h = n * cell
    for x, d in ((x0 - 4, 5), (x0 + n * cell + 4, -5)):
        parts.append(path(f"M{x + d},{y0 - 3} L{x},{y0 - 3} L{x},{y0 + h + 3} L{x + d},{y0 + h + 3}", INK, THIN))
    return "".join(parts)


def transpose():
    x0, y0, n, cell = 76, 20, 4, 37
    a, b = (0, 2), (2, 0)

    def fill(i, j):
        if (i, j) in (a, b):
            return ACCENT, 0.7
        return (GOLD, 0.35) if i == j else (ACCENT, 0.12)

    parts = [_matrix(x0, y0, n, cell, fill, {a: "a_{13}", b: "a_{31}"}),
             line(x0 - 6, y0 - 6, x0 + n * cell + 6, y0 + n * cell + 6, GOLD, THIN, dash="4 4")]
    (r1, c1), (r2, c2) = a, b
    p = (x0 + (c1 + 0.5) * cell + 4, y0 + (r1 + 1) * cell + 2)
    q = (x0 + (c2 + 1) * cell + 2, y0 + (r2 + 0.5) * cell + 4)
    parts.append(curved_arrow(*p, x0 + 2.4 * cell, y0 + 2.4 * cell, q[0] + 2, q[1] - 2, ACCENT, THIN, head=7))
    parts.append(curved_arrow(q[0] + 2, q[1] - 2, x0 + 2.4 * cell, y0 + 2.4 * cell, *p, ACCENT, THIN, head=7))
    return svg("transpose-figure", y0 + n * cell + 22, parts, "A matrix reflected in its main diagonal")


def trace():
    x0, y0, n, cell = 46, 22, 4, 36

    def fill(i, j):
        return (GOLD, 0.8) if i == j else (ACCENT, 0.12)

    parts = [_matrix(x0, y0, n, cell, fill)]
    end = (x0 + n * cell + 12, y0 + n * cell / 2)
    parts.append(arrow(*end, end[0] + 44, end[1], GOLD, STROKE, head=8))
    parts.append(label(end[0] + 76, end[1], "\\rm{tr} A", LABEL, GOLD))
    return svg("trace-figure", y0 + n * cell + 22, parts, "The diagonal entries of a matrix, which add up to its trace")


def _sign(perm):
    inversions = sum(1 for i in range(len(perm)) for j in range(i + 1, len(perm)) if perm[i] > perm[j])
    return -1 if inversions % 2 else 1


def determinant():
    """The six permutation patterns of a 3 by 3 matrix, even ones in blue and odd ones in gold."""
    perms = sorted(permutations(range(3)), key=lambda p: (-_sign(p), p))
    cell, parts = 17, []
    for k, perm in enumerate(perms):
        x0, y0 = 34 + (k % 3) * 88, 30 + (k // 3) * 92
        color = ACCENT if _sign(perm) > 0 else GOLD
        parts.append(_matrix(x0, y0, 3, cell, lambda i, j: (color, 0.85) if perm[i] == j else (ACCENT, 0.1)))
        parts.append(label(x0 - 18, y0 + 1.5 * cell, "+" if _sign(perm) > 0 else "−", 18, color))
    return svg("determinant-figure", 210, parts, "The six permutation patterns of a 3 by 3 matrix with their signs")


# ---------------------------------------------------------------- finite fields

def gf8_frobenius():
    """F_8 = F_2[a]/(a^3 + a + 1): the powers of a, and the minimal polynomials of the Frobenius orbits."""
    def times(u, v):
        # polynomials over F_2 as bit masks, reduced modulo a^3 + a + 1
        product = 0
        for k in range(3):
            if v >> k & 1:
                product ^= u << k
        for k in (4, 3):
            if product >> k & 1:
                product ^= 0b1011 << (k - 3)
        return product

    powers = [1]
    for _ in range(6):
        powers.append(times(powers[-1], 2))
    assert len(set(powers)) == 7
    orbits = [[0], [1, 2, 4], [3, 6, 5]]

    def minimal(orbit):
        # the product of (t - a^k) over the orbit, as coefficients in F_8 from the constant term up
        poly = [1]
        for k in orbit:
            root = powers[k]
            shifted = [0] + poly
            scaled = [times(c, root) for c in poly] + [0]
            poly = [s ^ c for s, c in zip(shifted, scaled)]
        return poly

    assert minimal([1, 2, 4]) == [1, 1, 0, 1]  # t^3 + t + 1
    assert minimal([3, 6, 5]) == [1, 0, 1, 1]  # t^3 + t^2 + 1
    return powers, orbits


def frobenius_orbits():
    """The nonzero elements of F_8 on a circle, with the Frobenius map drawn as arrows from a^k to a^2k."""
    _, orbits = gf8_frobenius()
    cx, cy, R = 150, 138, 96
    position = {k: polar(cx, cy, R, -90 + k * 360 / 7) for k in range(7)}
    colors = {0: GREEN, 1: ACCENT, 2: ACCENT, 4: ACCENT, 3: GOLD, 6: GOLD, 5: GOLD}
    parts = [circle(cx, cy, R, fill="none", stroke=LINE, width=GUIDE, dash="2 4")]
    for orbit in orbits[1:]:
        for k in orbit:
            (x1, y1), (x2, y2) = position[k], position[2 * k % 7]
            parts.append(arrow(x1, y1, x2, y2, colors[k], STROKE, start_gap=17, end_gap=17, head=8))
    # the fixed point 1 carries a loop
    x, y = position[0]
    parts.append(path(f"M{x - 9},{y - 12} C{x - 22},{y - 44} {x + 22},{y - 44} {x + 9},{y - 13}", GREEN, STROKE))
    parts.append(arrowhead(x + 8.5, y - 14, math.radians(100), GREEN, 7))
    for k, (x, y) in position.items():
        parts.append(node(x, y, "1" if k == 0 else ("α" if k == 1 else f"α^{k}"), r=16, size=15, stroke=colors[k]))
    return svg("frobenius-figure", 254, parts, "The Frobenius map on the seven nonzero elements of the field with eight elements")


def conjugate_cycle(sign):
    """The conjugates of x along the Frobenius cycle, gathered into their sum or product at the centre."""
    cx, cy, R = 150, 120, 86
    # the inner exponents as superscript digits, which stay legible at the size of a first superscript
    names = ["x", "x^q", "x^{q²}", "x^{q³}"]
    position = [polar(cx, cy, R, -90 + 90 * k) for k in range(4)]
    parts = [circle(cx, cy, R, fill="none", stroke=LINE, width=GUIDE, dash="2 4")]
    for k in range(4):
        a1, a2 = -90 + 90 * k, -90 + 90 * (k + 1)
        mid = (a1 + a2) / 2
        x, y = polar(cx, cy, R, mid)
        parts.append(path(_arc(cx, cy, R, a1 + 15, a2 - 15), ACCENT, STROKE))
        tx, ty = polar(cx, cy, R, a2 - 15)
        parts.append(arrowhead(tx, ty, math.radians(a2 - 15 + 90), ACCENT, 8))
        sx, sy = position[k]
        parts.append(arrow(sx, sy, cx, cy, GOLD, THIN, start_gap=22, end_gap=24, head=7, dash="3 3"))
    for (x, y), name in zip(position, names):
        parts.append(node(x, y, name, r=20, size=15))
    parts.append(circle(cx, cy, 20, fill=PANEL, stroke=GOLD, width=1.4))
    parts.append(label(cx, cy, sign, 22, GOLD))
    words = "sum" if sign == "Σ" else "product"
    return svg(f"conjugates-{words}-figure", 240, parts,
               f"The four conjugates of x under the Frobenius map, combined into their {words}")


def _arc(cx, cy, r, a1, a2):
    (x1, y1), (x2, y2) = polar(cx, cy, r, a1), polar(cx, cy, r, a2)
    return f"M{x1:.1f},{y1:.1f} A{r},{r} 0 0 1 {x2:.1f},{y2:.1f}"


# ---------------------------------------------------------------- Clifford algebras

def blade_lattice(signs=None):
    """The blades e_S for S in {1, 2, 3}, by grade, joined from e_S to e_(S + i); signs colour each grade by a sign."""
    rows = [[()], [(1,), (2,), (3,)], [(1, 2), (1, 3), (2, 3)], [(1, 2, 3)]]
    xs = {1: [150], 3: [82, 150, 218]}
    position = {}
    for grade, blades in enumerate(rows):
        for blade, x in zip(blades, xs[len(blades)]):
            position[blade] = (x, 30 + 62 * grade)
    parts = []
    for blade, (x1, y1) in position.items():
        for i in (1, 2, 3):
            if i not in blade:
                x2, y2 = position[tuple(sorted(blade + (i,)))]
                parts.append(line(x1, y1 + 12, x2, y2 - 12, LINE_STRONG, THIN))
    for blade, (x, y) in position.items():
        name = "1" if not blade else "e_{" + "".join(map(str, blade)) + "}"
        stroke = NODE if signs is None else (ACCENT if signs[len(blade)] > 0 else GOLD)
        fill_opacity = None if signs is None else 0.25
        fill = PANEL if signs is None else stroke
        parts.append(rect(x - 22, y - 12, 44, 24, fill=fill, stroke=stroke, width=THIN, radius=6, fill_opacity=fill_opacity))
        parts.append(label(x, y, name, 15, INK))
    for grade in range(4):
        if signs is not None:
            sign = signs[grade]
            parts.append(label(276, 30 + 62 * grade, "+" if sign > 0 else "−", 19, ACCENT if sign > 0 else GOLD))
    title = "The eight blades of a Clifford algebra on three generators, arranged by grade"
    if signs:
        title += ", with the sign of the involution on each grade"
    return svg("blade-lattice" + ("-signs" if signs else ""), 238, parts, title)


def clifford_involution(kind):
    rule = {"reversion": lambda k: k * (k - 1) // 2, "grade-involution": lambda k: k,
            "clifford-conjugation": lambda k: k * (k + 1) // 2}[kind]
    return blade_lattice({k: (-1) ** rule(k) for k in range(4)})


# ---------------------------------------------------------------- groups and Hopf algebras

def group_involution():
    """The cyclic group of order 6 on a circle, with g^k and g^-k mirrored across the horizontal axis."""
    cx, cy, R = 150, 116, 88
    position = {k: polar(cx, cy, R, 180 + 60 * k) for k in range(6)}
    parts = []
    for k in range(6):
        a1 = 180 + 60 * k
        parts.append(path(_arc(cx, cy, R, a1 + 13, a1 + 47), LINE_STRONG, THIN))
        tx, ty = polar(cx, cy, R, a1 + 47)
        parts.append(arrowhead(tx, ty, math.radians(a1 + 47 + 90), LINE_STRONG, 6))
    parts.append(line(cx - R - 26, cy, cx + R + 26, cy, LINE, GUIDE, dash="2 4"))
    for k in (1, 2):
        (x1, y1), (x2, y2) = position[k], position[6 - k]
        parts.append(arrow(x1, y1, x2, y2, GOLD, STROKE, start_gap=19, end_gap=19, head=8))
        parts.append(arrow(x2, y2, x1, y1, GOLD, STROKE, start_gap=19, end_gap=19, head=8))
    for k, (x, y) in position.items():
        fixed = k in (0, 3)
        parts.append(node(x, y, ["1", "g", "g^2", "g^3", "g^4", "g^5"][k], r=16, size=15, stroke=GOLD if fixed else NODE))
    return svg("group-involution-figure", 232, parts, "The cyclic group of order six, with each element joined to its inverse")


def fourier_transform():
    """The six coordinates of an algebra A mapped onto the block diagonal of C x C x M_2(C)."""
    parts = []
    vx, vy, vc = 34, 50, 20
    for k in range(6):
        parts.append(rect(vx, vy + k * vc + 1, vc - 2, vc - 2, fill=ACCENT, stroke=None, radius=3, fill_opacity=0.5))
    parts.append(label(vx + 9, vy - 18, "A", SMALL + 1, INK))
    parts.append(arrow(vx + 34, vy + 60, vx + 86, vy + 60, GOLD, STROKE, head=8))
    blocks = {(0, 0): 0, (1, 1): 1, (2, 2): 2, (2, 3): 2, (3, 2): 2, (3, 3): 2}
    colors = [GOLD, GREEN, ACCENT]
    mx, my, cell = 150, 50, 30
    parts.append(_matrix(mx, my, 4, cell, lambda i, j: (colors[blocks[(i, j)]], 0.7) if (i, j) in blocks else None))
    parts.append(label(mx + 60, my - 18, "ℂ × ℂ × M_2(ℂ)", SMALL, INK))
    return svg("fourier-figure", my + 4 * cell + 20, parts,
               "The six coordinates of a semisimple algebra mapped onto the blocks of a product of matrix algebras")


def _strand(points, color=ACCENT, width=2):
    return path("M" + " ".join(points), color, width)


def coproduct():
    """The comultiplication splits one strand into two, the product joins two into one; diagrams read upwards."""
    parts = []
    # comultiplication: one strand in at the bottom, two out at the top
    x, top, mid, bottom = 82, 26, 104, 176
    parts += [_strand([f"{x},{bottom}", f"L{x},{mid}"]),
              _strand([f"{x},{mid}", f"C{x},{mid - 34} {x - 42},{mid - 40} {x - 42},{top}"]),
              _strand([f"{x},{mid}", f"C{x},{mid - 34} {x + 42},{mid - 40} {x + 42},{top}"]),
              circle(x, mid, 5, fill=GOLD, stroke=None), label(x + 18, mid + 6, "Δ", 18, GOLD)]
    # the product, its mirror image
    x = 218
    parts += [_strand([f"{x},{top}", f"L{x},{mid}"], LINE_STRONG),
              _strand([f"{x},{mid}", f"C{x},{mid + 34} {x - 42},{mid + 40} {x - 42},{bottom}"], LINE_STRONG),
              _strand([f"{x},{mid}", f"C{x},{mid + 34} {x + 42},{mid + 40} {x + 42},{bottom}"], LINE_STRONG),
              circle(x, mid, 5, fill=MUTED, stroke=None), label(x + 18, mid - 6, "m", 18, MUTED)]
    parts.append(line(150, 30, 150, 172, LINE, GUIDE, dash="2 4"))
    return svg("comultiplication-figure", 200, parts,
               "String diagrams of the comultiplication, which splits a strand, and the product, which joins two")


def antipode():
    """m (S x id) Delta = eta epsilon, read from bottom to top."""
    x, bottom, split, box, join, top = 78, 196, 156, 104, 52, 14
    left, right = x - 30, x + 30
    parts = [_strand([f"{x},{bottom}", f"L{x},{split}"]),
             _strand([f"{x},{split}", f"C{x},{split - 22} {left},{split - 18} {left},{box + 14}"]),
             _strand([f"{left},{box - 14}", f"C{left},{join + 18} {x},{join + 22} {x},{join}"]),
             _strand([f"{x},{split}", f"C{x},{split - 22} {right},{split - 18} {right},{box}",
                      f"C{right},{join + 18} {x},{join + 22} {x},{join}"]),
             _strand([f"{x},{join}", f"L{x},{top}"]),
             rect(left - 14, box - 14, 28, 28, fill=PANEL, stroke=GOLD, width=1.4, radius=4),
             label(left, box, "S", 17, GOLD),
             circle(x, split, 4.5, fill=ACCENT, stroke=None), label(x + 15, split + 6, "Δ", 15, MUTED),
             circle(x, join, 4.5, fill=ACCENT, stroke=None), label(x + 15, join - 6, "m", 15, MUTED),
             label(150, 105, "=", 26, INK)]
    rx = 222
    parts += [_strand([f"{rx},{bottom}", f"L{rx},{split - 10}"]),
              circle(rx, split - 10, 5, fill=PANEL, stroke=ACCENT, width=2), label(rx + 17, split - 8, "ε", 16, MUTED),
              circle(rx, join + 10, 5, fill=PANEL, stroke=ACCENT, width=2), label(rx + 17, join + 12, "η", 16, MUTED),
              _strand([f"{rx},{join + 10}", f"L{rx},{top}"])]
    return svg("antipode-figure", 210, parts,
               "The antipode axiom as string diagrams: split, apply S to one branch, and join, equals counit then unit")


# ---------------------------------------------------------------- Lie and Jordan algebras

def sl2_killing():
    """The Gram matrix of the Killing form of sl_2 in the basis e, h, f, from the brackets of 2 by 2 matrices."""
    basis = {"e": ((0, 1), (0, 0)), "h": ((1, 0), (0, -1)), "f": ((0, 0), (1, 0))}
    names = list(basis)

    def mul(a, b):
        return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(2)) for j in range(2)) for i in range(2))

    def bracket(a, b):
        p, q = mul(a, b), mul(b, a)
        return tuple(tuple(p[i][j] - q[i][j] for j in range(2)) for i in range(2))

    def coordinates(m):
        # m = x e + y h + z f for a traceless m
        return (m[0][1], m[0][0], m[1][0])

    def ad(a):
        columns = [coordinates(bracket(a, basis[n])) for n in names]
        return [[columns[j][i] for j in range(3)] for i in range(3)]

    def trace_of_product(p, q):
        return sum(p[i][k] * q[k][i] for i in range(3) for k in range(3))

    return names, [[trace_of_product(ad(basis[a]), ad(basis[b])) for b in names] for a in names]


def killing_form():
    names, gram = sl2_killing()
    assert gram == [[0, 0, 4], [0, 8, 0], [4, 0, 0]]
    cell, left, top = 52, 72, 20
    parts = []
    for r in range(4):
        for c in range(4):
            x, y = left + c * cell, top + r * cell * 0.8
            header = r == 0 or c == 0
            value = None if header else gram[r - 1][c - 1]
            fill = PANEL_STRONG if header else (PANEL if not value else ACCENT)
            parts.append(rect(x, y, cell, cell * 0.8, fill=fill, stroke=LINE, width=1,
                              fill_opacity=0.3 if value else None))
            if r == 0 and c == 0:
                parts.append(label(x + cell / 2, y + cell * 0.4, "K", 17, GOLD))
            elif header:
                parts.append(label(x + cell / 2, y + cell * 0.4, names[(c or r) - 1], 17, GOLD))
            else:
                parts.append(label(x + cell / 2, y + cell * 0.4, str(value), 17, INK if value else MUTED))
    return svg("killing-form-figure", top * 2 + 4 * cell * 0.8, parts,
               "The Gram matrix of the Killing form of sl2 in the basis e, h, f")


def _boxes(y, specs, x0=None, size=34, gap=12):
    """A row of square boxes holding labels, each spec a (text, color)."""
    width = len(specs) * size + (len(specs) - 1) * gap
    x = (300 - width) / 2 if x0 is None else x0
    parts = []
    for text, color in specs:
        parts.append(rect(x, y, size, size, fill=color, stroke=color, width=THIN, radius=5, fill_opacity=0.18))
        parts.append(label(x + size / 2, y + size / 2, text, 18, INK))
        x += size + gap
    return "".join(parts)


def quadratic_representation():
    parts = [_boxes(20, [("x", ACCENT), ("y", GOLD), ("x", ACCENT)]),
             label(150, 88, "U_xy = 2x(xy) − x^2y", LABEL, INK)]
    return svg("quadratic-representation-figure", 108, parts,
               "The quadratic representation U_x y, which for matrices is the product x y x")


def jordan_triple():
    parts = [_boxes(20, [("x", ACCENT), ("y", GOLD), ("z", GREEN)], x0=28, size=30, gap=8),
             label(150, 35, "+", 20, INK),
             _boxes(20, [("z", GREEN), ("y", GOLD), ("x", ACCENT)], x0=166, size=30, gap=8),
             label(150, 82, "{x, y, z} = (xy)z + x(yz) − (xz)y", SMALL + 1, INK)]
    return svg("jordan-triple-figure", 102, parts,
               "The Jordan triple product, which for matrices is the average of x y z and z y x")


# ---------------------------------------------------------------- vectors

def inner_product():
    ox, oy = 40, 178
    x = (262, 128)
    y = (150, 40)
    ux, uy = x[0] - ox, x[1] - oy
    t = ((y[0] - ox) * ux + (y[1] - oy) * uy) / (ux * ux + uy * uy)
    foot = (ox + t * ux, oy + t * uy)
    ax = math.atan2(uy, ux)
    ay = math.atan2(y[1] - oy, y[0] - ox)
    r = 34
    parts = [line(*y, *foot, LINE_STRONG, THIN, dash="3 3"),
             line(ox, oy, *foot, GOLD, 4, opacity=0.55, cap="round"),
             arrow(ox, oy, *x, ACCENT, STROKE, head=9), arrow(ox, oy, *y, ACCENT, STROKE, head=9),
             path(f"M{ox + r * math.cos(ax):.1f},{oy + r * math.sin(ax):.1f} A{r},{r} 0 0 0 "
                  f"{ox + r * math.cos(ay):.1f},{oy + r * math.sin(ay):.1f}", GOLD, THIN),
             label(ox + 46 * math.cos((ax + ay) / 2), oy + 46 * math.sin((ax + ay) / 2), "θ", SMALL, GOLD),
             label(x[0] + 4, x[1] - 14, "x", LABEL, ACCENT), label(y[0] - 6, y[1] - 12, "y", LABEL, ACCENT),
             circle(ox, oy, 3, fill=INK, stroke=None)]
    return svg("inner-product-figure", 200, parts, "Two vectors x and y, the angle between them, and the projection of y onto x")


def cross_product():
    o = (96, 176)
    x = (o[0] + 128, o[1] + 4)
    y = (o[0] + 58, o[1] - 40)
    corner = (x[0] + y[0] - o[0], x[1] + y[1] - o[1])
    up = (o[0], o[1] - 150)
    parts = [path(f"M{o[0]},{o[1]} L{x[0]},{x[1]} L{corner[0]},{corner[1]} L{y[0]},{y[1]} z", None, fill=ACCENT,
                  fill_opacity=0.16),
             line(*x, *corner, LINE_STRONG, THIN, dash="3 3"), line(*y, *corner, LINE_STRONG, THIN, dash="3 3"),
             arrow(*o, *x, ACCENT, STROKE, head=9), arrow(*o, *y, ACCENT, STROKE, head=9),
             arrow(*o, *up, GOLD, 2, head=10),
             path(f"M{o[0]},{o[1] - 14} L{o[0] + 13},{o[1] - 13} L{o[0] + 13},{o[1] + 1}", MUTED, GUIDE),
             label(x[0] + 14, x[1] - 2, "x", LABEL, ACCENT), label(y[0] - 4, y[1] - 14, "y", LABEL, ACCENT),
             label(up[0] + 36, up[1] + 10, "x × y", LABEL, GOLD)]
    return svg("cross-product-figure", 200, parts,
               "Two vectors spanning a parallelogram, and their cross product orthogonal to both")


def rotation():
    cx, cy, rx, ry = 150, 116, 98, 30
    base = (cx, 184)
    parts = [line(cx, 214, cx, 26, LINE_STRONG, THIN), arrowhead(cx, 20, -math.pi / 2, LINE_STRONG, 9),
             label(cx + 14, 26, "u", LABEL, INK),
             path(f"M{cx - rx},{cy} A{rx},{ry} 0 0 0 {cx + rx},{cy}", LINE_STRONG, THIN),
             path(f"M{cx - rx},{cy} A{rx},{ry} 0 0 1 {cx + rx},{cy}", LINE, GUIDE, dash="3 4")]

    def on_ellipse(deg):
        a = math.radians(deg)
        return cx + rx * math.cos(a), cy + ry * math.sin(a)

    p, q = on_ellipse(160), on_ellipse(60)
    arc = [on_ellipse(160 - k * (100 / 24)) for k in range(25)]
    parts.append(path("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in arc[1:-2]), GOLD, 2))
    (ax, ay), (bx, by) = arc[-3], arc[-2]
    parts.append(arrowhead(bx, by, math.atan2(by - ay, bx - ax), GOLD, 9))
    parts += [line(*base, cx, cy, LINE, GUIDE, dash="2 3"),
              arrow(*base, *p, ACCENT, STROKE, head=9), arrow(*base, *q, ACCENT, STROKE, head=9),
              label(p[0] - 10, p[1] - 12, "v", LABEL, ACCENT), label(q[0] + 14, q[1] + 6, "v′", LABEL, ACCENT),
              label(on_ellipse(110)[0] + 2, on_ellipse(110)[1] + 16, "θ", SMALL, GOLD)]
    return svg("rotation-figure", 226, parts, "A vector v turned about the axis u through the angle theta")


def addition():
    o = (44, 182)
    x = (196, 160)
    y = (110, 70)
    s = (x[0] + y[0] - o[0], x[1] + y[1] - o[1])
    parts = [line(*x, *s, LINE_STRONG, THIN, dash="3 3"), line(*y, *s, LINE_STRONG, THIN, dash="3 3"),
             arrow(*o, *x, ACCENT, STROKE, head=9), arrow(*o, *y, ACCENT, STROKE, head=9),
             arrow(*o, *s, GOLD, 2, head=10),
             label(x[0] + 6, x[1] + 16, "x", LABEL, ACCENT), label(y[0] - 10, y[1] - 10, "y", LABEL, ACCENT),
             label(s[0] - 2, s[1] - 16, "x + y", LABEL, GOLD)]
    return svg("addition-figure", 204, parts, "Two vectors x and y and their sum, the diagonal of the parallelogram they span")


# ---------------------------------------------------------------- matrices

def _column(x0, y0, n, cell, fill):
    parts = []
    for i in range(n):
        spec = fill(i)
        color, opacity = spec
        parts.append(rect(x0 + 1.5, y0 + i * cell + 1.5, cell - 3, cell - 3, fill=color, stroke=None, radius=3,
                          fill_opacity=opacity))
    h = n * cell
    for x, d in ((x0 - 4, 5), (x0 + cell + 4, -5)):
        parts.append(path(f"M{x + d},{y0 - 3} L{x},{y0 - 3} L{x},{y0 + h + 3} L{x + d},{y0 + h + 3}", INK, THIN))
    return "".join(parts)


def matrix_vector(highlight=True):
    n, cell, x0, y0 = 4, 26, 26, 26
    row = 1
    a_fill = (lambda i, j: (ACCENT, 0.7) if i == row else (ACCENT, 0.14)) if highlight else (lambda i, j: (ACCENT, 0.4))
    parts = [_matrix(x0, y0, n, cell, a_fill),
             _column(x0 + n * cell + 22, y0, n, cell, lambda i: (ACCENT, 0.7 if highlight else 0.4)),
             label(x0 + n * cell + 22 + cell + 22, y0 + n * cell / 2, "=", 22, INK),
             _column(x0 + n * cell + 2 * cell + 64, y0, n, cell,
                     (lambda i: (GOLD, 0.85) if i == row else (GOLD, 0.2)) if highlight else (lambda i: (GOLD, 0.6)))]
    names = ("A", "x", "Ax") if highlight else ("M", "x", "Mx")
    ybot = y0 + n * cell + 18
    parts += [label(x0 + n * cell / 2, ybot, names[0], LABEL, INK),
              label(x0 + n * cell + 22 + cell / 2, ybot, names[1], LABEL, INK),
              label(x0 + n * cell + 2 * cell + 64 + cell / 2, ybot, names[2], LABEL, GOLD)]
    title = ("A matrix times a vector, with one row and the entry it produces highlighted" if highlight
             else "A fixed matrix applied to a coordinate vector")
    return svg("matrix-vector-figure" if highlight else "linear-transform-figure", ybot + 16, parts, title)


def matrix_product():
    """Row i of A against column j of B gives the entry (i, j) of AB."""
    n, cell, y0 = 3, 22, 14
    xs = (16, 112, 208)
    i, j = 1, 2
    parts = [_matrix(xs[0], y0, n, cell, lambda r, c: (ACCENT, 0.75) if r == i else (ACCENT, 0.13)),
             label(xs[0] + n * cell + 13, y0 + n * cell / 2, "·", 22, INK),
             _matrix(xs[1], y0, n, cell, lambda r, c: (ACCENT, 0.75) if c == j else (ACCENT, 0.13)),
             label(xs[1] + n * cell + 13, y0 + n * cell / 2, "=", 20, INK),
             _matrix(xs[2], y0, n, cell, lambda r, c: (GOLD, 0.9) if (r, c) == (i, j) else (GOLD, 0.13))]
    ybot = y0 + n * cell + 20
    parts += [label(xs[0] + n * cell / 2, ybot, "A", LABEL, INK), label(xs[1] + n * cell / 2, ybot, "B", LABEL, INK),
              label(xs[2] + n * cell / 2, ybot, "AB", LABEL, GOLD)]
    return svg("matrix-product-figure", ybot + 14, parts, "Row i of A and column j of B, which give the entry (i, j) of AB")


def gram_product():
    """A A^T: rows i and j of A pair up into the entry (i, j), and only the upper triangle is computed."""
    cell, y0 = 17, 34
    ri, rj = 0, 2
    ax, tx, cx = 18, 124, 222
    colors = {ri: ACCENT, rj: GOLD}
    parts = [_grid_matrix(ax, y0, 3, 4, cell, lambda r, c: (colors[r], 0.8) if r in colors else (ACCENT, 0.13)),
             label(ax + 4 * cell + 16, y0 + 1.5 * cell + 8, "·", 22, INK),
             _grid_matrix(tx, y0, 4, 3, cell, lambda r, c: (colors[c], 0.8) if c in colors else (ACCENT, 0.13)),
             label(tx + 3 * cell + 24, y0 + 1.5 * cell + 8, "=", 20, INK)]

    def fill(r, c):
        if (r, c) == (ri, rj):
            return GOLD, 0.9
        return (GOLD, 0.3) if r <= c else None

    parts.append(_grid_matrix(cx, y0 + 8, 3, 3, cell + 4, fill))
    ybot = y0 + 4 * cell + 24
    parts += [label(ax + 2 * cell, ybot, "A", LABEL, INK), label(tx + 1.5 * cell, ybot, "A^{\\rm{T}}", LABEL, INK),
              label(cx + 1.5 * (cell + 4), ybot, "AA^{\\rm{T}}", LABEL, GOLD)]
    return svg("gram-product-figure", ybot + 16, parts,
               "Two rows of A paired into one entry of A times its transpose, with only the upper triangle computed")


def _grid_matrix(x0, y0, rows, columns, cell, fill):
    parts = []
    for i in range(rows):
        for j in range(columns):
            spec = fill(i, j)
            x, y = x0 + j * cell, y0 + i * cell
            if spec is None:
                parts.append(rect(x + 2.5, y + 2.5, cell - 5, cell - 5, fill="none", stroke=LINE_STRONG, width=GUIDE,
                                  radius=2, dash="2 3"))
            else:
                parts.append(rect(x + 1.2, y + 1.2, cell - 2.4, cell - 2.4, fill=spec[0], stroke=None, radius=2.5,
                                  fill_opacity=spec[1]))
    h, w = rows * cell, columns * cell
    for x, d in ((x0 - 3.5, 4), (x0 + w + 3.5, -4)):
        parts.append(path(f"M{x + d},{y0 - 3} L{x},{y0 - 3} L{x},{y0 + h + 3} L{x + d},{y0 + h + 3}", INK, THIN))
    return "".join(parts)


def partial_product():
    """The terms x_ij y_jk of a 4 by 4 by 4 product in slices of fixed k, keeping those with i, j, or k last."""
    n, cell = 4, 13.5
    parts = []
    for k in range(n):
        x0 = 20 + k * (n * cell + 16)
        parts.append(_grid_matrix(x0, 14, n, n, cell,
                                  lambda i, j: (GOLD if k == n - 1 else ACCENT, 0.8) if n - 1 in (i, j, k) else None))
        parts.append(label(x0 + n * cell / 2, 14 + n * cell + 18, f"k = {k + 1}", SMALL, MUTED))
    return svg("partial-product-figure", 14 + n * cell + 34, parts,
               "The terms of a four by four matrix product in four slices, with the outer layer of terms kept")


def polarization():
    parts = [rect(32, 60, 54, 54, fill=PANEL, stroke=ACCENT, width=1.4, radius=8), label(59, 87, "p", 20, ACCENT),
             line(59, 150, 59, 116, ACCENT, 2), label(59, 164, "x", LABEL, INK),
             arrow(104, 87, 150, 87, GOLD, STROKE, head=8),
             rect(170, 60, 96, 54, fill=PANEL, stroke=GOLD, width=1.4, radius=8), label(218, 87, "P", 20, GOLD)]
    for k, x in enumerate((188, 218, 248)):
        parts += [line(x, 150, x, 116, ACCENT, 2), label(x, 164, f"x_{k + 1}", LABEL, INK)]
    parts.append(label(150, 30, "P(x, x, x) = 3!p(x)", LABEL, INK))
    return svg("polarization-figure", 180, parts,
               "A cubic form p and its polarization P, a symmetric trilinear form with P(x, x, x) = 6 p(x)")


def convolution():
    """Coefficients u_i v_j on the antidiagonal i + j = k add up to w_k."""
    n, cell, x0, y0 = 4, 34, 62, 30
    parts = [_table(lambda i, j: (ACCENT, 0.13), x0, y0, n, cell)]
    for k in range(2 * n - 1):
        cells = [(i, k - i) for i in range(n) if 0 <= k - i < n]
        color = ACCENT if k % 2 == 0 else GOLD
        (i1, j1), (i2, j2) = cells[0], cells[-1]
        points = [(x0 + (j + 0.5) * cell, y0 + (i + 0.5) * cell) for i, j in ((i1, j1), (i2, j2))]
        if len(cells) == 1:
            parts.append(circle(*points[0], 8, fill=color, stroke=None, fill_opacity=0.75))
        else:
            parts.append(f'<line x1="{points[0][0]:.1f}" y1="{points[0][1]:.1f}" x2="{points[1][0]:.1f}" '
                         f'y2="{points[1][1]:.1f}" stroke="{color}" stroke-width="16" stroke-linecap="round" '
                         f'stroke-opacity="0.75"/>')
        if k < n:
            x, y = x0 + (k + 0.5) * cell + 10, y0 - 10
        else:
            x, y = x0 + n * cell + 16, y0 + (k - n + 1.5) * cell - 10
        parts.append(label(x, y, f"w_{k}", 13, color))
    parts.append(label(x0 - 18, y0 + n * cell / 2, "u_i", LABEL, MUTED))
    parts.append(label(x0 + n * cell / 2, y0 + n * cell + 16, "v_j", LABEL, MUTED))
    return svg("convolution-figure", y0 + n * cell + 30, parts,
               "The products of coefficients arranged in a square, with each antidiagonal summing to one coefficient of the product")


def walsh_hadamard_butterfly():
    """Three butterfly stages on 8 values; each replaces a pair (a, b) by (a + b, a - b)."""
    n, rows = 3, 8
    xs = [38, 112, 186, 260]
    y0, pitch = 22, 25
    parts = []
    # check that the stages compute the transform sum over g of (-1)^(g.h) x_g
    values = [[1 if g == h else 0 for g in range(rows)] for h in range(rows)]
    matrix = [list(column) for column in values]
    for stage in range(n):
        bit = 1 << stage
        for k in range(rows):
            partner = k ^ bit
            # an output with the stage's bit set subtracts the value on its own row
            parts.append(line(xs[stage], y0 + partner * pitch, xs[stage + 1], y0 + k * pitch, ACCENT, THIN))
            parts.append(line(xs[stage], y0 + k * pitch, xs[stage + 1], y0 + k * pitch, GOLD if k & bit else ACCENT, THIN))
        matrix = [[matrix[g][h] + matrix[g ^ bit][h] if not g & bit else matrix[g ^ bit][h] - matrix[g][h]
                   for h in range(rows)] for g in range(rows)]
    for h in range(rows):
        for g in range(rows):
            assert matrix[h][g] == (-1) ** bin(g & h).count("1")
    for stage, x in enumerate(xs):
        for k in range(rows):
            parts.append(circle(x, y0 + k * pitch, 3.6, fill=INK if stage in (0, n) else MUTED, stroke=None))
    for k in range(rows):
        parts.append(note(xs[0] - 10, y0 + k * pitch, format(k, "03b"), size=12.5, anchor="end"))
    return svg("walsh-hadamard-figure", y0 + (rows - 1) * pitch + 22, parts,
               "The three butterfly stages of the fast Walsh-Hadamard transform on eight values")


# ---------------------------------------------------------------- operations added with the larger families

def anti_involution():
    """A rook diagram and its reflection top to bottom, which is the inverse partial bijection."""
    sigma = {1: 2, 2: 3}
    inverse = {b: a for a, b in sigma.items()}
    pitch, top, bottom = 30, 44, 124
    parts = []
    for x0, mapping, color in ((34, sigma, ACCENT), (206, inverse, GOLD)):
        for a, b in mapping.items():
            parts.append(line(x0 + (a - 1) * pitch, bottom, x0 + (b - 1) * pitch, top, color, 2.2, cap="round"))
        for y in (top, bottom):
            for k in range(3):
                parts.append(circle(x0 + k * pitch, y, 3.4, fill=INK, stroke=None))
    parts += [line(120, (top + bottom) / 2, 180, (top + bottom) / 2, LINE, GUIDE, dash="2 4"),
              curved_arrow(126, top + 4, 150, top - 16, 174, top + 4, MUTED, THIN, head=7),
              curved_arrow(174, bottom - 4, 150, bottom + 16, 126, bottom - 4, MUTED, THIN, head=7),
              label(150, (top + bottom) / 2 - 14, "∗", 24, INK),
              label(64, bottom + 26, "σ", LABEL, ACCENT), label(236, bottom + 26, "σ^{−1}", LABEL, GOLD)]
    return svg("anti-involution-figure", bottom + 42, parts,
               "A rook diagram and its reflection from top to bottom, the diagram of the inverse partial bijection")


def hadamard_product():
    """Two matrices multiplied entry by entry."""
    n, cell, y0 = 3, 22, 30
    xs = (16, 112, 208)
    cell_ij = (0, 2)
    parts = [_matrix(xs[0], y0, n, cell, lambda r, c: (ACCENT, 0.85) if (r, c) == cell_ij else (ACCENT, 0.25)),
             label(xs[0] + n * cell + 15, y0 + n * cell / 2, "∘", 20, INK),
             _matrix(xs[1], y0, n, cell, lambda r, c: (ACCENT, 0.85) if (r, c) == cell_ij else (ACCENT, 0.25)),
             label(xs[1] + n * cell + 15, y0 + n * cell / 2, "=", 20, INK),
             _matrix(xs[2], y0, n, cell, lambda r, c: (GOLD, 0.9) if (r, c) == cell_ij else (GOLD, 0.3))]
    ybot = y0 + n * cell + 20
    parts += [label(xs[0] + n * cell / 2, ybot, "a_{ij}", LABEL, INK), label(xs[1] + n * cell / 2, ybot, "b_{ij}", LABEL, INK),
              label(xs[2] + n * cell / 2, ybot, "a_{ij}b_{ij}", LABEL, GOLD)]
    return svg("hadamard-product-figure", ybot + 14, parts, "Two matrices multiplied entry by entry")


def p_map():
    """Three applications of ad_x, which the single map ad of the p-map replaces for p = 3."""
    xs, y = (30, 103, 176, 249), 104
    parts = []
    for k in range(3):
        parts.append(arrow(xs[k], y, xs[k + 1], y, ACCENT, STROKE, start_gap=9, end_gap=9, head=8))
        parts.append(label((xs[k] + xs[k + 1]) / 2, y + 18, "\\rm{ad}_x", SMALL, ACCENT))
    parts.append(curved_arrow(xs[0] + 4, y - 10, 140, y - 92, xs[3] - 4, y - 10, GOLD, STROKE, head=9))
    parts.append(label(140, y - 64, "\\rm{ad}(x^{[3]})", 17, GOLD))
    for x in xs:
        parts.append(circle(x, y, 5, fill=INK, stroke=None))
    parts += [label(xs[0], y + 24, "y", LABEL, INK)]
    return svg("p-map-figure", y + 40, parts, "Three steps of ad x, equal to one step of ad of the p-map of x for p = 3")


def weight():
    """The triangle of allele distributions of a gametic algebra, all of weight 1."""
    colors = [ACCENT, GOLD, GREEN]
    corners = [(150, 22), (70, 128), (230, 128)]
    parts = [path("M" + " L".join(f"{x},{y}" for x, y in corners) + " z", LINE_STRONG, STROKE, fill=ACCENT, fill_opacity=0.1)]
    mid = ((corners[1][0] + corners[2][0]) / 2, (corners[1][1] + corners[2][1]) / 2)
    parts.append(circle(*mid, 4.5, fill=INK, stroke=None))
    for k, ((x, y), color) in enumerate(zip(corners, colors)):
        parts.append(circle(x, y, 7, fill=color, stroke=None))
        dx = {0: 20, 1: -22, 2: 22}[k]
        parts.append(label(x + dx, y + (0 if k else 2), f"e_{k + 1}", LABEL, INK))
    line_y = 196
    parts += [line(30, line_y, 270, line_y, LINE_STRONG, THIN),
              circle(70, line_y, 3, fill=MUTED, stroke=None), label(70, line_y + 16, "0", SMALL, MUTED),
              circle(210, line_y, 6, fill=GOLD, stroke=None), label(210, line_y + 17, "1", SMALL, GOLD),
              curved_arrow(150, 138, 190, 160, 206, line_y - 10, GOLD, STROKE, head=8),
              label(196, 150, "ω", LABEL, GOLD)]
    return svg("weight-figure", line_y + 30, parts,
               "The triangle of allele distributions of a gametic algebra, which the weight sends to 1")


def evolution_operator():
    """The graph of e_1^2 = e_1 + e_2, e_2^2 = e_3, e_3^2 = e_1: an arrow from e_i to each term of e_i^2."""
    squares = {1: (1, 2), 2: (3,), 3: (1,)}
    position = {1: (70, 70), 2: (230, 70), 3: (150, 176)}
    parts = []
    for i, terms in squares.items():
        for k in terms:
            if k == i:
                x, y = position[i]
                parts.append(path(f"M{x - 12},{y - 14} C{x - 34},{y - 54} {x + 22},{y - 58} {x + 10},{y - 18}", ACCENT, STROKE))
                parts.append(arrowhead(x + 9.5, y - 17, math.radians(105), ACCENT, 8))
            else:
                parts.append(arrow(*position[i], *position[k], ACCENT, STROKE, start_gap=20, end_gap=20, head=9))
    for i, (x, y) in position.items():
        parts.append(node(x, y, f"e_{i}", r=17, size=16))
    return svg("evolution-operator-figure", 206, parts,
               "The evolution operator of a three-dimensional evolution algebra, drawn as a graph on its basis")


def quaternionic_inner_product():
    """The products of the conjugates of p_k with q_k, for k = 1, ..., n, gathered into their sum."""
    rows = [(1, 22), (2, 62), ("n", 128)]
    sx, sy = 220, 82
    parts = []
    for k, y in rows:
        parts.append(rect(40, y - 15, 30, 30, fill=ACCENT, stroke=ACCENT, width=THIN, radius=5, fill_opacity=0.18))
        parts.append(label(55, y, f"\\bar{{p}}_{k}", 16, INK))
        parts.append(rect(76, y - 15, 30, 30, fill=GOLD, stroke=GOLD, width=THIN, radius=5, fill_opacity=0.18))
        parts.append(label(91, y, f"q_{k}", 16, INK))
        parts.append(arrow(114, y, sx, sy, LINE_STRONG, THIN, end_gap=22, head=7))
    parts.append(label(73, 97, "⋮", 18, MUTED))
    parts += [circle(sx, sy, 20, fill=PANEL, stroke=GOLD, width=1.4), label(sx, sy, "Σ", 20, GOLD),
              arrow(sx + 22, sy, sx + 52, sy, GOLD, STROKE, head=8), label(sx + 62, sy, "z", LABEL, GOLD)]
    return svg("quaternionic-inner-product-figure", 152, parts,
               "The products of the conjugates of p1 to pn with q1 to qn, added into one quaternion")
