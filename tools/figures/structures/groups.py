"""Figures of the groups share: the cyclic groups on a clock face, a sublattice of Z^2, a plane over F_3, the
mirrors of a hexagon, the dicyclic group, unitriangular and Heisenberg matrices, an affine map of F_7, permutations
and wreath products, the cube of the hyperoctahedral group, the mirrors of W(A_2), Coxeter diagrams, a monomial
matrix, pictures of the finite linear groups, and the quadratic and Hermitian forms of the finite orthogonal and
unitary groups."""

import math

from ..draw import (ACCENT, GOLD, GREEN, INK, LINE, LINE_STRONG, MUTED, NODE, PANEL, PANEL_STRONG, SMALL, NOTE,
                    STROKE, arrow, arrowhead, circle, curved_arrow, label, line, note, path, polar, rect, svg)
from ..registry import Figure

ROSE = "#e39a8f"


# ---------------------------------------------------------------- abelian groups

def clock():
    """The cyclic group C_12 as addition modulo 12 on a clock face: 9 + 5 = 2."""
    cx, cy, r = 150, 104, 74
    parts = [circle(cx, cy, r + 14, fill=PANEL, stroke=LINE_STRONG, width=1.4)]
    for k in range(12):
        x, y = polar(cx, cy, r, -90 + 30 * k)
        hot = k in (9, 2)
        parts.append(circle(x, y, 11, fill=PANEL_STRONG, stroke=GOLD if hot else NODE, width=1.6 if hot else 1.2))
        parts.append(label(x, y, str(k), SMALL, GOLD if hot else INK))
    # the step of +5 from 9 to 2, drawn inside the dial through the five hours 10, 11, 0, 1, 2
    a0, a1 = -90 + 30 * 9, -90 + 30 * 14
    pts = [polar(cx, cy, r - 24, a0 + (a1 - a0) * t / 20) for t in range(21)]
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts[:-1])
    parts.append(path(d, ACCENT, 1.8))
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    parts.append(arrowhead(x2, y2, math.atan2(y2 - y1, x2 - x1), ACCENT, 8))
    parts.append(label(cx, cy - 6, "+5", SMALL + 1, ACCENT))
    return svg("groups-clock-figure", 208, parts, "The cyclic group of order twelve as addition on a clock face")


def lattice():
    """The sublattice 2Z x 4Z of Z^2 and the eight cosets in its fundamental box."""
    x0, y0, s = 54, 22, 20
    cols, rows = 12, 9
    oy = y0 + (rows - 1) * s
    parts = [rect(x0 - 8, oy - 3 * s - 8, s + 16, 3 * s + 16, fill=ACCENT, stroke=None, radius=5, fill_opacity=0.16)]
    for i in range(cols):
        for j in range(rows):
            x, y = x0 + i * s, oy - j * s
            if i % 2 == 0 and j % 4 == 0:
                parts.append(circle(x, y, 4.6, fill=GOLD, stroke=None))
            elif i < 2 and j < 4:
                parts.append(circle(x, y, 3.6, fill=ACCENT, stroke=None))
            else:
                parts.append(circle(x, y, 2.2, fill=MUTED, stroke=None))
    ox = x0
    parts.append(arrow(ox, oy, ox + 2 * s, oy, GOLD, 1.6, start_gap=5, end_gap=6, head=6))
    parts.append(arrow(ox, oy, ox, oy - 4 * s, GOLD, 1.6, start_gap=5, end_gap=6, head=6))
    parts.append(label(ox + 2 * s, oy + 17, "(2, 0)", NOTE, GOLD))
    parts.append(label(ox - 10, oy - 4 * s, "(0, 4)", NOTE, GOLD, anchor="end"))
    return svg("groups-lattice-figure", oy + 32, parts,
               "The lattice of integer points in the plane, the sublattice spanned by (2, 0) and (0, 4), and eight cosets")


def f3_plane():
    """The nine points of F_3^2, a subgroup (a line through 0) and one of its cosets."""
    x0, y0, s = 92, 30, 56
    sub = [(0, 0), (1, 1), (2, 2)]
    coset = [(1, 0), (2, 1), (0, 2)]
    pos = {(a, b): (x0 + a * s, y0 + (2 - b) * s) for a in range(3) for b in range(3)}
    parts = []
    for (u, v) in zip(sub, sub[1:]):
        (x1, y1), (x2, y2) = pos[u], pos[v]
        parts.append(line(x1 + 11, y1 - 11, x2 - 11, y2 + 11, GOLD, 1.4, dash="3 4"))
    for (a, b), (x, y) in pos.items():
        color = GOLD if (a, b) in sub else ACCENT if (a, b) in coset else MUTED
        parts.append(circle(x, y, 14, fill=PANEL_STRONG, stroke=color, width=1.8))
        parts.append(label(x, y, f"{a}{b}", NOTE + 1, INK if color != MUTED else MUTED))
    return svg("groups-f3-plane-figure", y0 * 2 + 2 * s, parts,
               "The nine points of the plane over the field with three elements, a subgroup, and a coset")


def hexagon():
    """A regular hexagon with its six mirrors and the rotation r by sixty degrees."""
    cx, cy, R = 150, 106, 70
    verts = [polar(cx, cy, R, -90 + 60 * k) for k in range(6)]
    parts = []
    for k in range(3):
        a = -90 + 60 * k
        p, q = polar(cx, cy, R + 22, a), polar(cx, cy, R + 22, a + 180)
        parts.append(line(p[0], p[1], q[0], q[1], MUTED, 1.0, dash="4 4"))
        a = -60 + 60 * k
        p, q = polar(cx, cy, R * 0.866 + 22, a), polar(cx, cy, R * 0.866 + 22, a + 180)
        parts.append(line(p[0], p[1], q[0], q[1], MUTED, 1.0, dash="1.5 4", cap="round"))
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in verts) + " Z"
    parts.append(path(d, LINE_STRONG, 1.8, fill=PANEL, fill_opacity=0.9))
    for (x, y) in verts:
        parts.append(circle(x, y, 4, fill=ACCENT, stroke=None))
    # the rotation r, an arc between two vertices outside the hexagon
    p1, p2 = polar(cx, cy, R + 12, -80), polar(cx, cy, R + 12, -20)
    c = polar(cx, cy, R + 34, -50)
    parts.append(curved_arrow(p1[0], p1[1], c[0], c[1], p2[0], p2[1], GOLD, 1.8, head=8))
    lx, ly = polar(cx, cy, R + 38, -50)
    parts.append(label(lx + 4, ly - 4, "r", SMALL + 2, GOLD))
    sx, sy = polar(cx, cy, R + 26, 90)
    parts.append(label(sx + 12, sy - 2, "s", SMALL + 2, ACCENT))
    return svg("groups-hexagon-figure", 212, parts, "A regular hexagon with its six mirror lines and a rotation")


def dicyclic():
    """Dic_3 in two rows: the powers of a above and the coset of x below, with 1 -> x -> a^3 under multiplication by x."""
    xs = [45 + 42 * k for k in range(6)]
    y1, y2 = 52, 142
    parts = []
    names_in = ["1", "a", "a^2", "a^3", "a^4", "a^5"]
    names_out = ["x", "ax", "a^2x", "a^3x", "a^4x", "a^5x"]
    parts.append(arrow(xs[0], y1, xs[0], y2, ACCENT, 1.6, start_gap=15, end_gap=18, head=7))
    parts.append(arrow(xs[0], y2, xs[3], y1, ACCENT, 1.6, start_gap=18, end_gap=15, head=7))
    for k in range(6):
        hot = k in (0, 3)
        parts.append(circle(xs[k], y1, 14, fill=PANEL_STRONG, stroke=GOLD if hot else NODE, width=1.5))
        parts.append(label(xs[k], y1, names_in[k], NOTE + 1, INK))
        parts.append(circle(xs[k], y2, 17, fill=PANEL_STRONG, stroke=ACCENT if k == 0 else NODE, width=1.5))
        parts.append(label(xs[k], y2, names_out[k], NOTE, INK))
    parts.append(label(xs[0] - 10, (y1 + y2) / 2, "x", SMALL, ACCENT, anchor="end"))
    parts.append(label((xs[0] + xs[3]) / 2 + 6, (y1 + y2) / 2 + 12, "x", SMALL, ACCENT))
    return svg("groups-dicyclic-figure", 190, parts,
               "The dicyclic group of order twelve: the powers of a, the coset of x, and x squared equal to a cubed")


def _matrix_cells(x0, y0, cell, entries, colors):
    parts = []
    n = len(entries)
    for i in range(n):
        for j in range(n):
            text = entries[i][j]
            color = colors[i][j]
            if color:
                parts.append(rect(x0 + j * cell + 1, y0 + i * cell + 1, cell - 2, cell - 2, fill=color, stroke=None,
                                  radius=3, fill_opacity=0.42))
            parts.append(label(x0 + j * cell + cell / 2, y0 + i * cell + cell / 2, text, SMALL + 1,
                               INK if color else MUTED))
    side = n * cell
    for x in (x0 - 4, x0 + side + 4):
        sgn = 1 if x < x0 else -1
        parts.append(path(f"M{x + 6 * sgn:.1f},{y0 - 2:.1f} L{x:.1f},{y0 - 2:.1f} L{x:.1f},{y0 + side + 2:.1f} "
                          f"L{x + 6 * sgn:.1f},{y0 + side + 2:.1f}", LINE_STRONG, 1.5))
    return parts


def unitriangular():
    """A 4 x 4 unitriangular matrix whose superdiagonals are coloured by the lower central series."""
    n, cell = 4, 38
    x0, y0 = 150 - n * cell / 2, 18
    layer = [None, ACCENT, GREEN, GOLD]
    entries = [["1" if i == j else ("0" if i > j else "∗") for j in range(n)] for i in range(n)]
    colors = [[layer[j - i] if j > i else None for j in range(n)] for i in range(n)]
    return svg("groups-unitriangular-figure", y0 * 2 + n * cell, _matrix_cells(x0, y0, cell, entries, colors),
               "An upper unitriangular four by four matrix, its superdiagonals shaded by the lower central series")


def heisenberg():
    """The matrix of an element (a, b, c) of the Heisenberg group H_5(q)."""
    n, cell = 4, 38
    x0, y0 = 150 - n * cell / 2, 18
    entries = [["1", "a_1", "a_2", "c"], ["0", "1", "0", "b_1"], ["0", "0", "1", "b_2"], ["0", "0", "0", "1"]]
    colors = [[None, ACCENT, ACCENT, GOLD], [None, None, None, GREEN], [None, None, None, GREEN], [None] * 4]
    return svg("groups-heisenberg-figure", y0 * 2 + n * cell, _matrix_cells(x0, y0, cell, entries, colors),
               "The four by four matrix of an element of the Heisenberg group of order q to the fifth")


def borel():
    """An invertible upper triangular matrix of the Borel subgroup B_4(q)."""
    n, cell = 4, 38
    x0, y0 = 150 - n * cell / 2, 18
    entries = [["d_1" if i == j else ("0" if i > j else "∗") for j in range(n)] for i in range(n)]
    entries = [[e.replace("d_1", f"d_{i + 1}") for e in row] for i, row in enumerate(entries)]
    colors = [[GOLD if i == j else (ACCENT if j > i else None) for j in range(n)] for i in range(n)]
    return svg("groups-borel-figure", y0 * 2 + n * cell, _matrix_cells(x0, y0, cell, entries, colors),
               "An invertible upper triangular matrix with nonzero diagonal entries")


def affine_matrix():
    """The block matrix [[A, b], [0, 1]] of the affine map x -> Ax + b."""
    n, cell = 4, 38
    x0, y0 = 150 - n * cell / 2, 18
    entries = [["", "", "", "b_1"], ["", "A", "", "b_2"], ["", "", "", "b_3"], ["0", "0", "0", "1"]]
    colors = [[ACCENT, ACCENT, ACCENT, GOLD], [ACCENT, ACCENT, ACCENT, GOLD], [ACCENT, ACCENT, ACCENT, GOLD],
              [None, None, None, None]]
    parts = _matrix_cells(x0, y0, cell, entries, colors)
    return svg("groups-affine-matrix-figure", y0 * 2 + n * cell, parts,
               "The block matrix of an affine map, with the linear part A and the translation b")


def symplectic_form():
    """The block matrix J = [[0, -I], [I, 0]] of the standard alternating form."""
    n, cell = 4, 38
    x0, y0 = 150 - n * cell / 2, 18
    entries = [["0", "0", "−1", "0"], ["0", "0", "0", "−1"], ["1", "0", "0", "0"], ["0", "1", "0", "0"]]
    colors = [[None, None, ROSE, None], [None, None, None, ROSE], [GREEN, None, None, None], [None, GREEN, None, None]]
    parts = _matrix_cells(x0, y0, cell, entries, colors)
    parts.append(line(x0 + 2 * cell, y0 - 6, x0 + 2 * cell, y0 + n * cell + 6, LINE, 1.0, dash="3 3"))
    parts.append(line(x0 - 6, y0 + 2 * cell, x0 + n * cell + 6, y0 + 2 * cell, LINE, 1.0, dash="3 3"))
    return svg("groups-symplectic-figure", y0 * 2 + n * cell, parts,
               "The matrix of the standard alternating form in four variables")


def monomial():
    """A monomial matrix of G(3, 1, 4), with cube roots of unity as its nonzero entries."""
    n, cell = 4, 38
    x0, y0 = 150 - n * cell / 2, 18
    perm = {0: 2, 1: 0, 2: 3, 3: 1}
    vals = {0: "ζ", 1: "1", 2: "ζ^2", 3: "ζ"}
    entries = [[vals[i] if perm[i] == j else "0" for j in range(n)] for i in range(n)]
    colors = [[(GOLD if vals[i] != "1" else ACCENT) if perm[i] == j else None for j in range(n)] for i in range(n)]
    return svg("groups-monomial-figure", y0 * 2 + n * cell, _matrix_cells(x0, y0, cell, entries, colors),
               "A four by four monomial matrix whose nonzero entries are cube roots of unity")


def gl_columns():
    """The columns of an invertible 3 x 3 matrix over F_q, chosen one after another."""
    cell, x0, y0 = 40, 66, 18
    parts = []
    colors = [ACCENT, GREEN, GOLD]
    counts = ["q^3 − 1", "q^3 − q", "q^3 − q^2"]
    for j in range(3):
        x = x0 + j * (cell + 24)
        parts.append(rect(x, y0, cell, 3 * cell, fill=colors[j], stroke=None, radius=5, fill_opacity=0.35))
        for i in range(3):
            parts.append(label(x + cell / 2, y0 + i * cell + cell / 2, f"v_{{{i + 1}{j + 1}}}", NOTE + 1, INK))
        parts.append(label(x + cell / 2, y0 + 3 * cell + 18, counts[j], NOTE, colors[j]))
    return svg("groups-gl-columns-figure", y0 + 3 * cell + 36, parts,
               "The three columns of an invertible matrix over a finite field, with the number of choices for each")


def sl_determinant():
    """The determinant maps GL_n(5) onto the four nonzero elements of F_5; its fibers are the four cosets of
    SL_n(5), the fiber over 1."""
    x0, y0, w, h, gap = 34, 30, 52, 70, 6
    parts = [label(150, 14, "\\rm{GL}_n(5)", NOTE + 1, MUTED)]
    for k in range(4):
        x = x0 + k * (w + gap)
        sl = k == 0
        parts.append(rect(x, y0, w, h, fill=GOLD if sl else ACCENT, stroke=None, radius=6,
                          fill_opacity=0.42 if sl else 0.22))
        if sl:
            parts.append(label(x + w / 2, y0 + h / 2, "\\rm{SL}_n(5)", NOTE, INK))
        cx = x + w / 2
        parts.append(arrow(cx, y0 + h + 4, cx, y0 + h + 40, GOLD if sl else LINE_STRONG, 1.4, end_gap=14))
        parts.append(circle(cx, y0 + h + 54, 13, fill=PANEL_STRONG, stroke=GOLD if sl else NODE, width=1.6))
        parts.append(label(cx, y0 + h + 54, str(k + 1), SMALL, INK))
    parts.append(label(x0 + 4 * (w + gap) + 8, y0 + h + 22, "\\rm{det}", NOTE, MUTED, anchor="start"))
    return svg("groups-sl-determinant-figure", y0 + h + 76, parts,
               "The determinant maps the general linear group over the field with five elements onto its four "
               "nonzero elements, and the special linear group is the fiber over 1")


def projective_line():
    """The six points of the projective line over F_5 and the involution x -> -1/x."""
    cx, cy, r = 150, 100, 72
    names = ["∞", "0", "1", "2", "3", "4"]
    # 0 <-> infinity, 1 <-> 4, and 2 and 3 fixed
    pos = {"0": -150, "∞": -30, "1": -90, "4": 150, "2": 30, "3": 90}
    pos = {"∞": -90, "0": 90, "1": 150, "4": 30, "2": -150, "3": -30}
    parts = [circle(cx, cy, r, fill="none", stroke=LINE, width=1.2)]
    pts = {k: polar(cx, cy, r, a) for k, a in pos.items()}
    for (u, v) in (("0", "∞"), ("1", "4")):
        (x1, y1), (x2, y2) = pts[u], pts[v]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        parts.append(path(f"M{x1:.1f},{y1:.1f} Q{(mx + cx) / 2:.1f},{(my + cy) / 2:.1f} {x2:.1f},{y2:.1f}", GOLD,
                          1.6, dash=None))
    for k in names:
        x, y = pts[k]
        fixed = k in ("2", "3")
        parts.append(circle(x, y, 13, fill=PANEL_STRONG, stroke=ACCENT if fixed else GOLD, width=1.6))
        parts.append(label(x, y, k, SMALL, INK))
    return svg("groups-projective-line-figure", 200, parts,
               "The six points of the projective line over the field with five elements and the involution x to -1/x")


# ---------------------------------------------------------------- metacyclic and Frobenius groups

def affine_f7():
    """The affine map x -> 3x + 1 of F_7: the six-cycle 0, 1, 4, 6, 5, 2 around a hexagon and the fixed point 3."""
    cx, cy, r = 150, 104, 72
    cycle = [0, 1, 4, 6, 5, 2]
    pts = {x: polar(cx, cy, r, -90 + 60 * k) for k, x in enumerate(cycle)}
    parts = []
    for k, x in enumerate(cycle):
        y = cycle[(k + 1) % 6]
        (x1, y1), (x2, y2) = pts[x], pts[y]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        c = (mx + (mx - cx) * 0.18, my + (my - cy) * 0.18)
        parts.append(curved_arrow(x1, y1, c[0], c[1], x2, y2, ACCENT, 1.5, head=7, start_gap=14, end_gap=15))
    for x, (px, py) in pts.items():
        parts.append(circle(px, py, 13, fill=PANEL_STRONG, stroke=NODE, width=1.4))
        parts.append(label(px, py, str(x), SMALL, INK))
    parts.append(circle(cx, cy, 15, fill=PANEL_STRONG, stroke=GOLD, width=1.8))
    parts.append(label(cx, cy, "3", SMALL, GOLD))
    return svg("groups-affine-f7-figure", 208, parts,
               "The affine map x to 3x + 1 of the field with seven elements: a six-cycle and the single fixed point 3")


def permutation():
    """The permutation 1 -> 3, 2 -> 1, 3 -> 5, 4 -> 4, 5 -> 2 of five letters as a crossing diagram."""
    sigma = {1: 3, 2: 1, 3: 5, 4: 4, 5: 2}
    xs = {k: 50 + (k - 1) * 50 for k in range(1, 6)}
    top, bottom = 34, 136
    parts = []
    colors = {1: ACCENT, 2: GREEN, 3: GOLD, 4: MUTED, 5: ROSE}
    for k, v in sigma.items():
        x1, x2 = xs[k], xs[v]
        parts.append(path(f"M{x1},{top + 12} C{x1},{(top + bottom) / 2} {x2},{(top + bottom) / 2} {x2},{bottom - 12}",
                          colors[k], 2.0))
    for k in range(1, 6):
        parts.append(circle(xs[k], top, 11, fill=PANEL_STRONG, stroke=NODE, width=1.4))
        parts.append(label(xs[k], top, str(k), SMALL, INK))
        parts.append(circle(xs[k], bottom, 11, fill=PANEL_STRONG, stroke=NODE, width=1.4))
        parts.append(label(xs[k], bottom, str(k), SMALL, INK))
    return svg("groups-permutation-figure", 170, parts, "A permutation of five letters drawn as a crossing diagram")


def wreath():
    """Three copies of G permuted by S_3: each block holds an element g_i, and the arrows show the 3-cycle."""
    parts = []
    xs = [60, 150, 240]
    y = 112
    names = ["g_1", "g_2", "g_3"]
    for x, n in zip(xs, names):
        parts.append(rect(x - 34, y - 26, 68, 52, fill=PANEL_STRONG, stroke=NODE, width=1.4, radius=8))
        parts.append(label(x, y - 6, "G", SMALL, MUTED))
        parts.append(label(x, y + 13, n, SMALL, INK))
    parts.append(curved_arrow(xs[0], y - 30, (xs[0] + xs[1]) / 2, y - 62, xs[1], y - 30, GOLD, 1.6, head=7))
    parts.append(curved_arrow(xs[1], y - 30, (xs[1] + xs[2]) / 2, y - 62, xs[2], y - 30, GOLD, 1.6, head=7))
    parts.append(curved_arrow(xs[2] + 8, y + 30, xs[1], y + 82, xs[0] - 8, y + 30, GOLD, 1.6, head=7))
    parts.append(label(150, y + 70, "σ ∈ S_3", SMALL, GOLD))
    return svg("groups-wreath-figure", 196, parts, "Three copies of a group G permuted cyclically by the symmetric group S3")


# ---------------------------------------------------------------- reflection groups

def cube():
    """The cube [-1, 1]^3 in an oblique projection, with the three coordinate axes."""
    s, dx, dy = 76, 34, -26
    ox, oy = 96, 160
    front = [(ox, oy), (ox + s, oy), (ox + s, oy - s), (ox, oy - s)]
    back = [(x + dx, y + dy) for x, y in front]
    parts = []
    for k in range(4):
        a, b = back[k], back[(k + 1) % 4]
        dash = "4 4" if k in (0, 3) else None
        parts.append(line(a[0], a[1], b[0], b[1], LINE_STRONG, 1.4, dash=dash))
    for k in range(4):
        dash = "4 4" if k == 0 else None
        parts.append(line(front[k][0], front[k][1], back[k][0], back[k][1], LINE_STRONG, 1.4, dash=dash))
    d = "M" + " L".join(f"{x},{y}" for x, y in front) + " Z"
    parts.append(path(d, LINE_STRONG, 1.6, fill=PANEL, fill_opacity=0.5))
    for x, y in front + back:
        parts.append(circle(x, y, 3.6, fill=ACCENT, stroke=None))
    c = (ox + s / 2 + dx / 2, oy - s / 2 + dy / 2)
    parts.append(arrow(c[0], c[1], c[0] + 72, c[1], GOLD, 1.6, head=7))
    parts.append(arrow(c[0], c[1], c[0], c[1] - 76, GOLD, 1.6, head=7))
    parts.append(arrow(c[0], c[1], c[0] - 24, c[1] + 18, GOLD, 1.6, head=7))
    parts.append(label(c[0] + 84, c[1], "e_1", SMALL, GOLD))
    parts.append(label(c[0] + 14, c[1] - 80, "e_2", SMALL, GOLD))
    parts.append(label(c[0] - 32, c[1] + 4, "e_3", SMALL, GOLD))
    return svg("groups-cube-figure", 184, parts, "The cube with corners at plus or minus one and its three coordinate axes")


def mirrors_a2():
    """The three mirrors of W(A_2) and its six chambers, one of them shaded, with the walls s_1 and s_2."""
    cx, cy, R = 150, 106, 80
    parts = []
    a, b = polar(cx, cy, R, -90), polar(cx, cy, R, -30)
    parts.append(path(f"M{cx},{cy} L{a[0]:.1f},{a[1]:.1f} A{R},{R} 0 0 1 {b[0]:.1f},{b[1]:.1f} Z", None, 0,
                      fill=GOLD, fill_opacity=0.28))
    for ang in (-90, -30, 30):
        p, q = polar(cx, cy, R, ang), polar(cx, cy, R, ang + 180)
        parts.append(line(p[0], p[1], q[0], q[1], LINE_STRONG, 1.6))
    lx, ly = polar(cx, cy, R + 14, -90)
    parts.append(label(lx, ly, "s_1", SMALL, ACCENT))
    lx, ly = polar(cx, cy, R + 14, -30)
    parts.append(label(lx + 4, ly, "s_2", SMALL, ACCENT))
    gx, gy = polar(cx, cy, R * 0.55, -60)
    parts.append(circle(gx, gy, 4, fill=GOLD, stroke=None))
    return svg("groups-mirrors-a2-figure", 212, parts, "Three mirror lines through the origin and six chambers")


def _cox_node(x, y):
    return circle(x, y, 8, fill=PANEL, stroke=NODE, width=1.8)


def _cox_edge(p, q, m=3):
    (x1, y1), (x2, y2) = p, q
    length = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    out = line(x1 + ux * 8, y1 + uy * 8, x2 - ux * 8, y2 - uy * 8, LINE_STRONG, 1.6)
    if m != 3:
        out += label((x1 + x2) / 2, (y1 + y2) / 2 - 12, str(m), SMALL, GOLD)
    return out


def coxeter(nodes, edges, names, name, title, height=110, gaps=()):
    parts = [_cox_edge(nodes[i], nodes[j], m) for (i, j, m) in edges]
    for (i, j) in gaps:
        (x1, y1), (x2, y2) = nodes[i], nodes[j]
        parts.append(line(x1 + 12, y1, x2 - 12, y2, LINE_STRONG, 1.5, dash="1.5 5", cap="round"))
    parts += [_cox_node(x, y) for x, y in nodes]
    for (x, y), n, place in names:
        if place == "below":
            parts.append(label(x, y + 22, n, NOTE + 1, MUTED))
        elif place == "right":
            parts.append(label(x + 14, y, n, NOTE + 1, MUTED, anchor="start"))
        else:
            parts.append(label(x, y - 20, n, NOTE + 1, MUTED))
    return svg(name, height, parts, title)


def _chain(xs, y):
    return [(x, y) for x in xs]


def coxeter_dn():
    y = 60
    pts = _chain([30, 74, 144, 188], y) + [(232, y - 30), (232, y + 30)]
    edges = [(0, 1, 3), (2, 3, 3), (3, 4, 3), (3, 5, 3)]
    names = [(pts[0], "s_1", "below"), (pts[1], "s_2", "below"), (pts[2], "s_{n-3}", "below"),
             (pts[3], "s_{n-2}", "below"), (pts[4], "s_{n-1}", "right"), (pts[5], "s_n", "right")]
    return coxeter(pts, edges, names, "groups-coxeter-figure", "The Coxeter diagram of type D_n", 124, gaps=[(1, 2)])


def coxeter_e(rank):
    step = 38
    x0 = (300 - (rank - 2) * step) / 2
    chain = _chain([x0 + k * step for k in range(rank - 1)], 46)
    branch = (chain[2][0], 46 + 42)
    pts = chain + [branch]
    edges = [(k, k + 1, 3) for k in range(rank - 2)] + [(2, rank - 1, 3)]
    labels = ["s_1", "s_3", "s_4"] + [f"s_{k}" for k in range(5, rank + 1)]
    names = [(p, n, "above") for p, n in zip(chain, labels)] + [(branch, "s_2", "right")]
    return coxeter(pts, edges, names, "groups-coxeter-figure", f"The Coxeter diagram of type E{rank}", 112)


def coxeter_path(ms, kind):
    k = len(ms) + 1
    step = 60 if k <= 4 else 50
    x0 = 150 - (k - 1) * step / 2
    pts = _chain([x0 + i * step for i in range(k)], 58)
    edges = [(i, i + 1, m) for i, m in enumerate(ms)]
    names = [(p, f"s_{i + 1}", "below") for i, p in enumerate(pts)]
    return coxeter(pts, edges, names, "groups-coxeter-figure", f"The Coxeter diagram of type {kind}", 100)


def cyclic_action(mult, gen, base, name):
    """Conjugation by an element of order two on the eight powers of an element of order eight, a -> mult * a mod 8."""
    cx, cy, r = 150, 104, 72
    pts = {a: polar(cx, cy, r, -90 + 45 * a) for a in range(8)}
    parts = [circle(cx, cy, r, fill="none", stroke=LINE, width=1.0)]
    done = set()
    for a in range(8):
        b = (mult * a) % 8
        if a == b or (b, a) in done:
            continue
        done.add((a, b))
        (x1, y1), (x2, y2) = pts[a], pts[b]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        c = (mx + (cx - mx) * 0.45, my + (cy - my) * 0.45)
        parts.append(curved_arrow(x1, y1, c[0], c[1], x2, y2, ACCENT, 1.4, head=6, start_gap=15, end_gap=15))
        parts.append(curved_arrow(x2, y2, c[0], c[1], x1, y1, ACCENT, 1.4, head=6, start_gap=15, end_gap=15))
    for a, (x, y) in pts.items():
        fixed = (mult * a) % 8 == a
        parts.append(circle(x, y, 13, fill=PANEL_STRONG, stroke=GOLD if fixed else NODE, width=1.6))
        parts.append(label(x, y, base if a == 1 else ("1" if a == 0 else f"{base}^{a}"), NOTE + 1, INK))
    return svg(name, 208, parts, f"Conjugation by {gen} on the eight powers of {base}")


def polar_form_plus():
    """The polar form of x_1 y_1 + x_2 y_2, the symmetric block matrix [[0, I], [I, 0]]."""
    n, cell = 4, 38
    x0, y0 = 150 - n * cell / 2, 18
    entries = [["0", "0", "1", "0"], ["0", "0", "0", "1"], ["1", "0", "0", "0"], ["0", "1", "0", "0"]]
    colors = [[None, None, GREEN, None], [None, None, None, GREEN], [GREEN, None, None, None], [None, GREEN, None, None]]
    parts = _matrix_cells(x0, y0, cell, entries, colors)
    parts.append(line(x0 + 2 * cell, y0 - 6, x0 + 2 * cell, y0 + n * cell + 6, LINE, 1.0, dash="3 3"))
    parts.append(line(x0 - 6, y0 + 2 * cell, x0 + n * cell + 6, y0 + 2 * cell, LINE, 1.0, dash="3 3"))
    return svg("groups-polar-form-figure", y0 * 2 + n * cell, parts,
               "The matrix of the polar form of a quadratic form of plus type in four variables")



# ---------------------------------------------------------------- forms over F_7

def _f7_grid(x0, y0, step, color_of, radius_of):
    """The 49 points (x, y) of F_7^2 with coordinates from -3 to 3, the origin at the centre and y growing upwards."""
    parts = [line(x0 - 3 * step - 8, y0, x0 + 3 * step + 8, y0, LINE, 1.0),
             line(x0, y0 - 3 * step - 8, x0, y0 + 3 * step + 8, LINE, 1.0)]
    for a in range(-3, 4):
        for b in range(-3, 4):
            parts.append(circle(x0 + a * step, y0 - b * step, radius_of(a, b), fill=color_of(a, b), stroke=None))
    return parts


def conic_f7():
    """The isotropic points of the ternary form x^2 + y^2 - z^2 over F_7, the projective conic x^2 + y^2 = z^2.

    Since -1 is not a square modulo 7, no point with z = 0 is isotropic, so all q + 1 = 8 points of the conic lie in
    the chart z = 1, where they are the solutions of x^2 + y^2 = 1."""
    conic = {(a, b) for a in range(-3, 4) for b in range(-3, 4) if (a * a + b * b - 1) % 7 == 0}
    assert len(conic) == 8 and not any((a * a + b * b) % 7 == 0 for a in range(1, 7) for b in range(7))
    x0, y0, step = 150, 98, 22
    parts = _f7_grid(x0, y0, step, lambda a, b: GOLD if (a, b) in conic else MUTED,
                     lambda a, b: 5.2 if (a, b) in conic else 2.2)
    for k in range(-3, 4):
        parts.append(label(x0 + k * step, y0 + 3 * step + 22, str(k).replace("-", "−"), NOTE, MUTED))
        parts.append(label(x0 - 3 * step - 22, y0 - k * step, str(k).replace("-", "−"), NOTE, MUTED))
    parts.append(label(x0, y0 + 3 * step + 46, "x^2 + y^2 = z^2,  z = 1", SMALL, GOLD))
    return svg("groups-conic-f7-figure", y0 + 3 * step + 62, parts,
               "The eight isotropic points of the quadratic form x^2 + y^2 - z^2 over the field with seven elements, "
               "all in the chart z = 1")


def hyperbolic_and_anisotropic():
    """The vectors of F_7^2 where the forms xy and x^2 + y^2 take the values 0 and 1.

    The hyperbolic plane xy has the two isotropic lines x = 0 and y = 0 and q - 1 = 6 vectors of value 1; the norm form
    x^2 + y^2 of F_49 = F_7(i) is anisotropic, zero only at the origin, and has q + 1 = 8 vectors of norm 1."""
    forms = [("xy", lambda a, b: a * b), ("x^2 + y^2", lambda a, b: a * a + b * b)]
    step, y0 = 15, 82
    parts = []
    for x0, (name, q) in zip((80, 220), forms):
        def color(a, b, q=q):
            v = q(a, b) % 7
            return GOLD if v == 0 else ACCENT if v == 1 else MUTED

        def radius(a, b, q=q):
            return 2 if q(a, b) % 7 > 1 else 4.4
        parts += _f7_grid(x0, y0, step, color, radius)
        parts.append(label(x0, y0 + 3 * step + 26, name, SMALL + 1, INK))
    assert sum((a * b) % 7 == 1 for a in range(7) for b in range(7)) == 6
    assert sum((a * a + b * b) % 7 == 1 for a in range(7) for b in range(7)) == 8
    ly = y0 + 3 * step + 56
    parts += [circle(92, ly, 4.4, fill=GOLD, stroke=None), note(102, ly, "value 0", NOTE, GOLD, anchor="start"),
              circle(170, ly, 4.4, fill=ACCENT, stroke=None), note(180, ly, "value 1", NOTE, ACCENT, anchor="start")]
    return svg("groups-minus-planes-figure", ly + 16, parts,
               "The vectors of the plane over the field with seven elements where the hyperbolic form xy and the "
               "anisotropic form x^2 + y^2 take the values 0 and 1")


def hermitian():
    """The Gram matrix of a Hermitian form over F_(q^2), conjugate across its diagonal, with x-bar := x^q."""
    n, cell = 3, 44
    x0, y0 = 150 - n * cell / 2, 18
    pairs = {(0, 1): ("u", ACCENT), (0, 2): ("v", GREEN), (1, 2): ("w", ROSE)}
    entries = [[f"d_{i + 1}" for _ in range(n)] for i in range(n)]
    colors = [[GOLD] * n for _ in range(n)]
    for (i, j), (name, color) in pairs.items():
        entries[i][j], entries[j][i] = name, f"\\bar{{{name}}}"
        colors[i][j] = colors[j][i] = color
    parts = _matrix_cells(x0, y0, cell, entries, colors)
    parts.append(label(150, y0 + n * cell + 26, "\\bar{x} = x^q,  d_i ∈ 𝔽_q", SMALL + 1, INK))
    return svg("groups-hermitian-figure", y0 + n * cell + 44, parts,
               "A three by three Hermitian matrix over the field with q squared elements: its diagonal entries lie in "
               "the subfield with q elements, and entries mirrored across the diagonal are conjugate")


FIGURES = [
    Figure("groups-clock", clock, "Addition modulo $12$ on a clock face: $9 + 5 = 2$."),
    Figure("groups-lattice", lattice, "The quotient of $\\mathbb{Z}^2$ by $2\\mathbb{Z} \\oplus 4\\mathbb{Z}$ has eight cosets."),
    Figure("groups-f3-plane", f3_plane, "A subgroup of $\\mathbb{F}_3^2$ and one of its cosets."),
    Figure("groups-hexagon", hexagon, "The dihedral group $D_6$: a rotation and six mirrors."),
    Figure("groups-dicyclic", dicyclic, "In $\\mathrm{Dic}_3$ the element $x$ squares to $a^3$."),
    Figure("groups-unitriangular", unitriangular, "Unitriangular matrices, layered by the lower central series."),
    Figure("groups-heisenberg", heisenberg, "An element $(a, b, c)$ of $H_5(q)$ as a matrix."),
    Figure("groups-borel", borel, "An invertible upper triangular matrix of $B_4(q)$."),
    Figure("groups-affine-matrix", affine_matrix, "The matrix of the affine map $x \\mapsto Ax + b$."),
    Figure("groups-semidihedral", lambda: cyclic_action(3, "s", "r", "groups-semidihedral-figure"),
           "Conjugation by $s$ in $SD_{16}$ sends $r^a$ to $r^{3a}$."),
    Figure("groups-modular", lambda: cyclic_action(5, "b", "a", "groups-modular-figure"),
           "Conjugation by $b$ in $M_{16}$ sends $a^i$ to $a^{5i}$."),
    Figure("groups-polar-form", polar_form_plus, "The polar form of $x_1y_1 + x_2y_2$ pairs $x_i$ with $y_i$."),
    Figure("groups-symplectic-form", symplectic_form, "The alternating form $J$ that $\\mathrm{Sp}_4(q)$ preserves."),
    Figure("groups-monomial", monomial, "A monomial matrix of $G(3, 1, 4)$, with $\\zeta \\coloneqq e^{2\\pi i/3}$."),
    Figure("groups-gl-columns", gl_columns, "Choosing the columns of an invertible matrix one by one."),
    Figure("groups-sl-determinant", sl_determinant,
           "The determinant on $\\mathrm{GL}_n(5)$, whose fiber over $1$ is $\\mathrm{SL}_n(5)$."),
    Figure("groups-projective-line", projective_line, "The map $x \\mapsto -1/x$ on the projective line over $\\mathbb{F}_5$."),
    Figure("groups-affine-f7", affine_f7, "The map $x \\mapsto 3x + 1$ of $\\mathbb{F}_7$, fixing only $3$."),
    Figure("groups-permutation", permutation, "A permutation of five letters as a crossing diagram."),
    Figure("groups-wreath", wreath, "The wreath product $G \\wr S_3$ permutes three copies of $G$."),
    Figure("groups-cube", cube, "The cube $[-1, 1]^3$, whose symmetries are the signed permutations."),
    Figure("groups-mirrors-a2", mirrors_a2, "Three mirrors of $W(A_2)$ bound six chambers."),
    Figure("groups-coxeter-dn", coxeter_dn, "The Coxeter diagram of $W(D_n)$."),
    Figure("groups-coxeter-e6", lambda: coxeter_e(6), "The Coxeter diagram of $W(E_6)$."),
    Figure("groups-coxeter-e7", lambda: coxeter_e(7), "The Coxeter diagram of $W(E_7)$."),
    Figure("groups-coxeter-e8", lambda: coxeter_e(8), "The Coxeter diagram of $W(E_8)$."),
    Figure("groups-coxeter-f4", lambda: coxeter_path([3, 4, 3], "F4"), "The Coxeter diagram of $W(F_4)$."),
    Figure("groups-coxeter-g2", lambda: coxeter_path([6], "G2"), "The Coxeter diagram of $W(G_2)$."),
    Figure("groups-coxeter-h3", lambda: coxeter_path([3, 5], "H3"), "The Coxeter diagram of $W(H_3)$."),
    Figure("groups-coxeter-h4", lambda: coxeter_path([3, 3, 5], "H4"), "The Coxeter diagram of $W(H_4)$."),
    Figure("groups-conic-f7", conic_f7, "The eight isotropic points of $x^2 + y^2 - z^2$ over $\\mathbb{F}_7$."),
    Figure("groups-minus-planes", hyperbolic_and_anisotropic,
           "A hyperbolic plane $xy$ and an anisotropic plane $x^2 + y^2$ over $\\mathbb{F}_7$."),
    Figure("groups-hermitian", hermitian, "A Hermitian matrix, with conjugate entries across the diagonal."),
]

OBJECTS = {
    "cyclic-groups": "groups-clock",
    "finitely-generated-abelian-groups": "groups-lattice",
    "free-abelian-groups": "groups-lattice",
    "finite-abelian-groups": "groups-lattice",
    "elementary-abelian-groups": "groups-f3-plane",
    "dihedral-groups": "groups-hexagon",
    "generalized-dihedral-groups": "groups-hexagon",
    "dicyclic-groups": "groups-dicyclic",
    "generalized-quaternion-groups": "quaternion-group",
    "heisenberg-groups-over-finite-fields": "groups-heisenberg",
    "unitriangular-groups-over-finite-fields": "groups-unitriangular",
    "extraspecial-groups": "groups-heisenberg",
    "semidihedral-groups": "groups-semidihedral",
    "modular-p-groups": "groups-modular",
    "plus-type-orthogonal-groups-over-finite-fields": "groups-polar-form",
    "odd-dimensional-orthogonal-groups-over-finite-fields": "groups-conic-f7",
    "minus-type-orthogonal-groups-over-finite-fields": "groups-minus-planes",
    "unitary-groups-over-finite-fields": "groups-hermitian",
    "affine-groups-of-the-line": "groups-affine-f7",
    "frobenius-groups-of-order-pd": "groups-affine-f7",
    "symmetric-groups": "groups-permutation",
    "wreath-products": "groups-wreath",
    "hyperoctahedral-groups": "groups-cube",
    "coxeter-groups-of-type-d": "groups-coxeter-dn",
    "coxeter-group-e6": "groups-coxeter-e6",
    "coxeter-group-e7": "groups-coxeter-e7",
    "coxeter-group-e8": "groups-coxeter-e8",
    "coxeter-group-f4": "groups-coxeter-f4",
    "coxeter-group-g2": "groups-coxeter-g2",
    "coxeter-group-h3": "groups-coxeter-h3",
    "coxeter-group-h4": "groups-coxeter-h4",
    "complex-reflection-groups": "groups-monomial",
    "general-linear-groups-over-finite-fields": "groups-gl-columns",
    "special-linear-groups-over-finite-fields": "groups-sl-determinant",
    "borel-subgroups-over-finite-fields": "groups-borel",
    "projective-general-linear-groups": "groups-projective-line",
    "symplectic-groups-over-finite-fields": "groups-symplectic-form",
    "affine-general-linear-groups-over-finite-fields": "groups-affine-matrix",
}

FAMILIES = {
    "abelian-groups": "groups-clock",
    "dihedral-and-dicyclic-groups": "groups-hexagon",
    "p-groups-and-nilpotent-groups": "groups-unitriangular",
    "metacyclic-and-frobenius-groups": "groups-affine-f7",
    "symmetric-groups-and-wreath-products": "groups-permutation",
    "finite-reflection-groups": "groups-mirrors-a2",
    "exceptional-finite-coxeter-groups": "groups-coxeter-e8",
    "finite-linear-and-classical-groups": "groups-gl-columns",
    "group-algebras-of-solvable-groups": "fourier-transform",
    "reflection-group-algebras": "fourier-transform",
    "finite-linear-group-algebras": "fourier-transform",
}
