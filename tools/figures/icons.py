"""Small icons for the category cards, each a reduced drawing of its category's figure without labels."""

import math

from .draw import (ACCENT, GOLD, GREEN, INK, LINE_STRONG, PANEL, arrowhead, circle, icon, line, path, polar, rect)
from .families import a2_roots, staircase, tamari_pentagon


def matrix_product():
    parts = []
    for x0, lit in ((3, lambda i, j: i == 1), (26, lambda i, j: j == 2)):
        for i in range(3):
            for j in range(3):
                parts.append(rect(x0 + j * 6.6, 14 + i * 6.6, 5.6, 5.6, fill=ACCENT, stroke=None, radius=1,
                                  fill_opacity=0.95 if lit(i, j) else 0.3))
    return icon(parts)


def cyclic_shift():
    parts = [circle(24, 24, 15, fill="none", stroke=ACCENT, width=2.2)]
    for k in range(6):
        x, y = polar(24, 24, 15, -90 + 60 * k)
        parts.append(circle(x, y, 3.6, fill=GOLD if k == 0 else PANEL, stroke=GOLD if k == 0 else ACCENT, width=1.8))
    return icon(parts)


def frobenius():
    position = {k: polar(24, 25, 17, -90 + k * 360 / 7) for k in range(7)}
    parts = []
    for orbit, color in (((1, 2, 4), ACCENT), ((3, 6, 5), GOLD)):
        d = "M" + " L".join(f"{position[k][0]:.1f},{position[k][1]:.1f}" for k in orbit) + " z"
        parts.append(path(d, color, 2, join="round"))
    for k, (x, y) in position.items():
        parts.append(circle(x, y, 2.6, fill=GREEN if k == 0 else INK, stroke=None))
    return icon(parts)


def monomial_staircase():
    standard = set(staircase())
    parts = []
    for a, b in standard:
        parts.append(rect(6 + a * 8.4, 37 - (b + 1) * 8.4 + 3, 7, 7, fill=ACCENT, stroke=None, radius=1.2,
                          fill_opacity=0.95 if (a, b) == (0, 0) else 0.5))
    steps = [(0, 4), (1, 4), (1, 2), (3, 2), (3, 0)]
    parts.append(path("M" + " L".join(f"{5.3 + a * 8.4:.1f},{40.7 - b * 8.4:.1f}" for a, b in steps), GOLD, 2))
    return icon(parts)


def root_system():
    roots = a2_roots()
    parts = []
    first = roots[(0, 1)]
    turn = -math.atan2(first[1], first[0])
    for key, (x, y) in roots.items():
        rx, ry = x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn)
        tx, ty = 24 + rx * 12.5, 24 - ry * 12.5
        color = GOLD if key == (0, 2) else ACCENT
        angle = math.atan2(ty - 24, tx - 24)
        parts.append(line(24, 24, tx - 3 * math.cos(angle), ty - 3 * math.sin(angle), color, 2))
        parts.append(arrowhead(tx + 2 * math.cos(angle), ty + 2 * math.sin(angle), angle, color, 6))
    return icon(parts)


def tamari():
    order, edges = tamari_pentagon()
    position = {t: polar(24, 26, 16, a) for t, a in zip(order, [-90, -18, 54, 126, 198])}
    parts = [line(*position[a], *position[b], ACCENT, 2) for a, b in edges]
    parts += [circle(x, y, 4, fill=PANEL, stroke=GOLD, width=2) for x, y in position.values()]
    return icon(parts)


def blade_lattice():
    rows = [[24], [12, 24, 36], [12, 24, 36], [24]]
    position = {}
    blades = [[()], [(1,), (2,), (3,)], [(1, 2), (1, 3), (2, 3)], [(1, 2, 3)]]
    for grade, (xs, row) in enumerate(zip(rows, blades)):
        for x, blade in zip(xs, row):
            position[blade] = (x, 7 + grade * 11.3)
    parts = []
    for blade, (x1, y1) in position.items():
        for i in (1, 2, 3):
            if i not in blade:
                parts.append(line(x1, y1, *position[tuple(sorted(blade + (i,)))], LINE_STRONG, 1.4))
    parts += [circle(x, y, 3.4, fill=ACCENT if len(b) % 2 else GOLD, stroke=None) for b, (x, y) in position.items()]
    return icon(parts)


def rook():
    parts = [line(10, 38, 24, 24, ACCENT, 2.4, cap="round"), line(38, 38, 38, 24, ACCENT, 2.4, cap="round"),
             line(24, 24, 10, 10, GOLD, 2.4, cap="round"), line(10, 24, 38, 10, GOLD, 2.4, cap="round")]
    parts += [circle(x, y, 2.6, fill=INK, stroke=None) for x in (10, 24, 38) for y in (10, 24, 38)]
    return icon(parts)


def temperley_lieb():
    parts = [path("M10,8 C10,17 24,17 24,8", ACCENT, 2.2), path("M10,40 C10,31 24,31 24,40", ACCENT, 2.2),
             path("M10,24 C10,16 24,16 24,24 C24,32 10,32 10,24", GOLD, 2.4), line(38, 8, 38, 40, ACCENT, 2.2)]
    return icon(parts)


def antipode():
    parts = [line(24, 44, 24, 36, ACCENT, 2.2), line(24, 12, 24, 4, ACCENT, 2.2),
             path("M24,36 C24,30 13,31 13,26", ACCENT, 2.2), path("M13,22 C13,17 24,18 24,12", ACCENT, 2.2),
             path("M24,36 C24,30 35,31 35,24 C35,17 24,18 24,12", ACCENT, 2.2),
             rect(8, 19, 10, 10, fill=PANEL, stroke=GOLD, width=1.8, radius=2)]
    return icon(parts)


def cw_tensor():
    support = {(1, 1, 0), (2, 2, 0), (0, 1, 1), (1, 0, 1), (0, 2, 2), (2, 0, 2)}
    parts = []
    for k in range(3):
        for i in range(3):
            for j in range(3):
                lit = (i, j, k) in support
                parts.append(rect(1 + k * 16 + j * 4.9, 17 + i * 4.9, 4.3, 4.3, fill=GOLD if lit and k == 0 else ACCENT,
                                  stroke=None, radius=0.7, fill_opacity=0.95 if lit else 0.22))
    return icon(parts)


def structure_cube():
    s = 10.5
    c30, s30 = s * math.cos(math.radians(30)), s * math.sin(math.radians(30))

    def pt(i, j, k):
        return 24 + i * c30 - j * c30, 27 + i * s30 + j * s30 - k * s

    faces = [(GOLD, 0.6, lambda a, b: [pt(a, b, 2), pt(a + 1, b, 2), pt(a + 1, b + 1, 2), pt(a, b + 1, 2)]),
             (ACCENT, 0.7, lambda a, b: [pt(2, a, b), pt(2, a + 1, b), pt(2, a + 1, b + 1), pt(2, a, b + 1)]),
             (ACCENT, 0.4, lambda a, b: [pt(a, 2, b), pt(a + 1, 2, b), pt(a + 1, 2, b + 1), pt(a, 2, b + 1)])]
    parts = []
    for color, opacity, corners in faces:
        for a in range(2):
            for b in range(2):
                d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in corners(a, b)) + " z"
                parts.append(path(d, PANEL, 1, fill=color, fill_opacity=opacity, join="round"))
    return icon(parts)


def structure_constants():
    parts = []
    for i in range(4):
        for j in range(4):
            lit = (i, j) == (1, 2)
            parts.append(rect(6 + j * 9.5, 6 + i * 9.5, 8, 8, fill=GOLD if lit else ACCENT, stroke=None, radius=1.5,
                              fill_opacity=0.95 if lit else (0.45 if i == 1 or j == 2 else 0.2)))
    return icon(parts)


def latin_square():
    """A Latin square of order four, each symbol in its own color, for loops and quasigroups."""
    square = [[0, 1, 2, 3], [1, 0, 3, 2], [2, 3, 0, 1], [3, 2, 1, 0]]
    colors = [(GOLD, 0.95), (ACCENT, 0.9), (ACCENT, 0.45), (GREEN, 0.75)]
    parts = []
    for i, row in enumerate(square):
        for j, symbol in enumerate(row):
            color, opacity = colors[symbol]
            parts.append(rect(6 + j * 9.5, 6 + i * 9.5, 8, 8, fill=color, stroke=None, radius=1.5, fill_opacity=opacity))
    return icon(parts)


def cayley_hexagon():
    """The Cayley graph of the symmetric group on three letters for two transpositions, a hexagon."""
    position = [polar(24, 24, 16, -90 + 60 * k) for k in range(6)]
    parts = [line(*position[k], *position[(k + 1) % 6], ACCENT if k % 2 == 0 else GOLD, 2.2) for k in range(6)]
    parts += [circle(x, y, 3.4, fill=PANEL, stroke=INK, width=1.6) for x, y in position]
    return icon(parts)


def periodic_grid():
    """A small grid of cells in the arrangement of a periodic table, for the finite simple groups."""
    cells = [(0, 0), (7, 0), (0, 1), (1, 1), (5, 1), (6, 1), (7, 1)] + [(c, 2) for c in range(8)] + \
            [(c, 3) for c in range(8)] + [(c, 4.6) for c in range(1, 7)]
    parts = []
    for c, r in cells:
        color = GOLD if c == 0 else GREEN if c == 7 else ACCENT
        parts.append(rect(3 + c * 5.4, 9 + r * 5.6, 4.6, 4.6, fill=color, stroke=None, radius=0.8,
                          fill_opacity=0.5 if r > 4 else 0.9))
    return icon(parts)


def rotation_arc():
    """A rotation about an axis, for the Lie groups."""
    parts = [line(24, 6, 24, 42, LINE_STRONG, 1.6, cap="round"),
             path("M10,28 C10,38 38,38 38,28", ACCENT, 2.4), path("M38,28 C38,20 30,18 26,18", ACCENT, 2.4, dash="3 3"),
             arrowhead(12, 23, math.radians(-100), GOLD, 7)]
    return icon(parts)


def operation_table():
    """The table of a binary operation on three elements, for magmas, semigroups, and quandles."""
    table = [[0, 2, 1], [2, 1, 0], [1, 0, 2]]
    parts = []
    for i, row in enumerate(table):
        for j, value in enumerate(row):
            parts.append(rect(8 + j * 11, 8 + i * 11, 10, 10, fill=[ACCENT, GOLD, GREEN][value], stroke=None, radius=1.6,
                              fill_opacity=0.85))
    return icon(parts)


def sign_grid():
    """The signs of products of the units of a Cayley-Dickson loop, for the loop and quasigroup algebras."""
    signs = [[1, 1, 1, 1], [1, -1, 1, -1], [1, -1, -1, 1], [1, 1, -1, -1]]
    parts = []
    for i, row in enumerate(signs):
        for j, sign in enumerate(row):
            parts.append(rect(6 + j * 9.5, 6 + i * 9.5, 8, 8, fill=ACCENT if sign > 0 else GOLD, stroke=None,
                              radius=1.5, fill_opacity=0.9 if sign > 0 else 0.75))
    return icon(parts)
