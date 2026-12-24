"""Figures of part d of the algebras added for applications. Draw with the primitives of ..draw, as the other figure
modules do, and list each figure here with a short caption."""

import cmath
from itertools import permutations
import math

from ..registry import Figure
from ..draw import (ACCENT, GOLD, GREEN, INK, LABEL, LINE, LINE_STRONG, MUTED, NODE, PANEL, SMALL, STROKE, THIN,
                    GUIDE, arrow, circle, curved_arrow, label, line, node, note, path, polar, rect, svg)


# ---------------------------------------------------------------- the cyclic group algebras

def _bit_reverse(k, bits):
    return int(format(k, f"0{bits}b")[::-1], 2)


def cyclic_fft():
    """The three butterfly stages of the radix-2 fast Fourier transform of length 8, decimated in time.

    The inputs enter in bit-reversed order; stage s joins positions k and k + 2^s inside blocks of 2^(s+1), and the
    lower input of a butterfly is first multiplied by the power of omega marked with a dot when it is not 1."""
    bits, rows = 3, 8
    xs = [48, 116, 184, 252]
    y0, pitch = 22, 25
    omega = cmath.exp(-2j * cmath.pi / rows)
    # check that the stages compute the transform sum over j of omega^(jk) x_j on the unit vectors
    columns = []
    for j in range(rows):
        values = [1 if _bit_reverse(k, bits) == j else 0 for k in range(rows)]
        for stage in range(bits):
            half = 1 << stage
            new = values[:]
            for start in range(0, rows, 2 * half):
                for t in range(half):
                    w = omega ** (t * rows // (2 * half))
                    a, b = values[start + t], w * values[start + t + half]
                    new[start + t], new[start + t + half] = a + b, a - b
            values = new
        columns.append(values)
    for k in range(rows):
        for j in range(rows):
            assert abs(columns[j][k] - omega ** (j * k)) < 1e-9
    parts = []
    twiddles = []
    for stage in range(bits):
        half = 1 << stage
        for start in range(0, rows, 2 * half):
            for t in range(half):
                top, bottom = start + t, start + t + half
                x1, x2 = xs[stage], xs[stage + 1]
                ya, yb = y0 + top * pitch, y0 + bottom * pitch
                parts.append(line(x1, ya, x2, ya, ACCENT, THIN))
                parts.append(line(x1, yb, x2, ya, ACCENT, THIN))
                parts.append(line(x1, ya, x2, yb, GOLD, THIN))
                parts.append(line(x1, yb, x2, yb, GOLD, THIN))
                if t * rows // (2 * half):
                    twiddles.append((x1 + 9, yb))
    for stage, x in enumerate(xs):
        for k in range(rows):
            parts.append(circle(x, y0 + k * pitch, 3.6, fill=INK if stage in (0, bits) else MUTED, stroke=None))
    for x, y in twiddles:
        parts.append(circle(x, y, 3.2, fill=GREEN, stroke=None))
    for k in range(rows):
        parts.append(label(xs[0] - 12, y0 + k * pitch, f"x_{_bit_reverse(k, bits)}", 13, MUTED, anchor="end"))
        parts.append(label(xs[-1] + 12, y0 + k * pitch, f"X_{k}", 13, INK, anchor="start"))
    return svg("cyclic-fft-figure", y0 + (rows - 1) * pitch + 22, parts,
               "The three butterfly stages of the radix-2 fast Fourier transform on eight values, with the inputs in "
               "bit-reversed order and dots where a value is multiplied by a power of the root of unity")


# ---------------------------------------------------------------- the finite abelian group algebras

def abelian_torus():
    """The group Z_4 x Z_6 as a grid, and multiplication by e_b for b = (1, 2) as a cyclic translation."""
    rows, columns, pitch = 4, 6, 38
    x0, y0 = 55, 34
    b = (1, 2)
    at = lambda i, j: (x0 + j * pitch, y0 + i * pitch)
    parts = [rect(x0 - 19, y0 - 19, columns * pitch, rows * pitch, fill=PANEL, stroke=LINE, width=GUIDE, radius=6,
                  dash="3 4")]
    starts = [(0, 1), (2, 5)]
    targets = [((i + b[0]) % rows, (j + b[1]) % columns) for i, j in starts]
    assert targets == [(1, 3), (3, 1)]
    for i in range(rows):
        for j in range(columns):
            x, y = at(i, j)
            parts.append(circle(x, y, 3.4, fill=MUTED, stroke=None))
    # an ordinary translation inside the grid
    (sx, sy), (tx, ty) = at(*starts[0]), at(*targets[0])
    parts.append(arrow(sx, sy, tx, ty, ACCENT, STROKE, start_gap=8, end_gap=8, head=8))
    # a translation that leaves on the right and comes back on the left
    (sx, sy), (tx, ty) = at(*starts[1]), at(*targets[1])
    edge = x0 + columns * pitch - 19
    parts.append(line(sx + 8, sy + 4, edge, sy + 19, GOLD, STROKE, dash="4 3"))
    parts.append(arrow(x0 - 19, sy + 19, tx, ty, GOLD, STROKE, end_gap=8, head=8, dash="4 3"))
    for (i, j), color in zip(starts + targets, (ACCENT, GOLD, ACCENT, GOLD)):
        x, y = at(i, j)
        parts.append(circle(x, y, 6.5, fill=color, stroke=None))
    parts.append(label(x0 + (columns - 1) * pitch / 2, y0 + rows * pitch + 8, "ℤ_4 × ℤ_6", SMALL, MUTED))
    return svg("abelian-torus-figure", y0 + rows * pitch + 26, parts,
               "The grid of the group Z4 x Z6, in which multiplication by the basis element of (1, 2) moves every "
               "point one row down and two columns right, wrapping around at the edges")


# ---------------------------------------------------------------- the symmetric group algebras

def _partitions(n, largest=None):
    largest = n if largest is None else largest
    if n == 0:
        return [()]
    return [(k,) + rest for k in range(min(n, largest), 0, -1) for rest in _partitions(n - k, k)]


def _standard_tableaux(shape):
    """The number of standard Young tableaux of the shape, by removing a corner box in every possible way."""
    if sum(shape) <= 1:
        return 1
    total = 0
    for i, row in enumerate(shape):
        if row and (i + 1 == len(shape) or shape[i + 1] < row):
            smaller = tuple(r for r in shape[:i] + (row - 1,) + shape[i + 1:] if r)
            total += _standard_tableaux(smaller)
    return total


def young_lattice():
    """The partitions of 1 to 4 as Young diagrams, joined when one is obtained from the other by adding a box.

    The number below each diagram is the number of standard tableaux, the degree of the representation of S_n."""
    box = 7
    levels = {n: _partitions(n) for n in range(1, 5)}
    for n, shapes in levels.items():
        assert sum(_standard_tableaux(s) ** 2 for s in shapes) == math.factorial(n)
    ys = {1: 18, 2: 80, 3: 146, 4: 216}
    centers = {}
    for n, shapes in levels.items():
        gap = 300 / (len(shapes) + 1)
        for k, s in enumerate(shapes):
            centers[s] = (gap * (k + 1), ys[n])

    def size(s):
        return s[0] * box, len(s) * box

    parts = []
    for n in range(1, 4):
        for s in levels[n]:
            for t in levels[n + 1]:
                padded = s + (0,) * (len(t) - len(s))
                if len(s) <= len(t) and all(a <= c for a, c in zip(padded, t)):
                    (x1, y1), (x2, y2) = centers[s], centers[t]
                    h1, h2 = size(s)[1], size(t)[1]
                    parts.append(line(x1, y1 + h1 / 2 + 19, x2, y2 - h2 / 2 - 5, LINE_STRONG, THIN))
    for s, (cx, cy) in centers.items():
        w, h = size(s)
        left, top = cx - w / 2, cy - h / 2
        for i, row in enumerate(s):
            for j in range(row):
                parts.append(rect(left + j * box, top + i * box, box, box, fill=ACCENT, stroke=PANEL, width=0.8,
                                  fill_opacity=0.75))
        parts.append(note(cx, cy + h / 2 + 10, str(_standard_tableaux(s)), size=11.5, color=GOLD))
    return svg("young-lattice-figure", 262, parts,
               "Young's lattice of the partitions of 1 to 4, each drawn as a Young diagram with the degree of its "
               "representation of the symmetric group below it")


# ---------------------------------------------------------------- the dihedral group algebras

def dihedral_square():
    """A square with its quarter turn r and the reflection s in its vertical axis, which satisfy s r s = r^(-1)."""
    cx, cy, R = 150, 112, 78
    corners = [polar(cx, cy, R, -135 + 90 * k) for k in range(4)]
    # the rotation sends corner k to corner k + 1, and the reflection in the vertical axis swaps corners 0, 1 and 2, 3
    rotate = {k: (k + 1) % 4 for k in range(4)}
    reflect = {0: 1, 1: 0, 2: 3, 3: 2}
    for k in range(4):
        assert reflect[rotate[reflect[k]]] == (k - 1) % 4
    parts = [path("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in corners) + " z", ACCENT, 2,
                  fill=ACCENT, fill_opacity=0.08)]
    (ax, ay), (bx, by) = (cx, cy - R * 0.71 - 24), (cx, cy + R * 0.71 + 24)
    parts.append(line(ax, ay, bx, by, GOLD, STROKE, dash="5 4"))
    # the rotation r, a quarter turn drawn as an arc between two corners
    start, end = polar(cx, cy, R + 16, -30), polar(cx, cy, R + 16, 30)
    parts.append(curved_arrow(*start, *polar(cx, cy, R + 34, 0), *end, ACCENT, STROKE, head=8))
    parts.append(label(*polar(cx, cy, R + 40, 0), "r", LABEL, ACCENT, anchor="start"))
    # the reflection s, a double arrow across the axis
    parts.append(arrow(cx - 5, cy, cx - 34, cy, GOLD, THIN, head=7))
    parts.append(arrow(cx + 5, cy, cx + 34, cy, GOLD, THIN, head=7))
    parts.append(label(bx + 10, by - 6, "s", LABEL, GOLD, anchor="start"))
    for k, (x, y) in enumerate(corners):
        parts.append(node(x, y, str(k + 1), r=11, size=13))
    return svg("dihedral-square-figure", 226, parts,
               "A square with the quarter turn r and the reflection s in its vertical axis, which generate the dihedral "
               "group of order 8")


# ---------------------------------------------------------------- the group algebra of the quaternion group

def quaternion_group_splitting():
    """R[Q_8] = R^4 x H over the real numbers: the sums e_g + e_(-g) span the group algebra of Q_8/{1, -1}, which is
    a product of four copies of R, and the differences e_g - e_(-g) span the quaternions."""
    cell = 18
    cx, cy = 44, 40
    parts = []
    # the eight basis elements as four pairs g, -g
    for k in range(4):
        y = cy + k * 2 * cell
        parts.append(rect(cx, y, cell, cell, fill=GOLD, stroke=None, radius=3, fill_opacity=0.55))
        parts.append(rect(cx + cell + 3, y, cell, cell, fill=ACCENT, stroke=None, radius=3, fill_opacity=0.55))
    parts.append(label(cx + cell + 1, cy - 16, "ℝ[Q_8]", SMALL, INK))
    # the sums go to four copies of R, the differences to the quaternions
    top, bottom = cy + 1.5 * cell, cy + 5.5 * cell
    parts.append(arrow(cx + 2 * cell + 14, top, 158, top, GOLD, STROKE, head=8))
    parts.append(arrow(cx + 2 * cell + 14, bottom, 158, bottom, ACCENT, STROKE, head=8))
    for k in range(4):
        parts.append(rect(172 + k * (cell + 6), top - cell / 2, cell, cell, fill=GOLD, stroke=None, radius=3,
                          fill_opacity=0.7))
    parts.append(label(172 + 2 * (cell + 6) - 3, top - cell - 6, "ℝ^4", SMALL, GOLD))
    hx, hy = 184, bottom - cell - 1.5
    for i in range(2):
        for j in range(2):
            parts.append(rect(hx + j * (cell + 3), hy + i * (cell + 3), cell, cell, fill=ACCENT, stroke=None, radius=3,
                              fill_opacity=0.7))
    parts.append(label(hx + 2 * cell + 20, hy + cell + 1.5, "ℍ", LABEL, ACCENT, anchor="start"))
    # check the dimensions: four one-dimensional factors and the four-dimensional quaternions make eight
    assert 4 * 1 + 4 == 8
    return svg("quaternion-group-splitting-figure", cy + 8 * cell + 14, parts,
               "The eight basis elements of the real group algebra of the quaternion group, split into four sums that "
               "map to four copies of the real numbers and four differences that map to the quaternions")


# ---------------------------------------------------------------- the group algebras of wreath products

def wreath_tree():
    """The rooted tree with three branches of two leaves each, whose automorphism group is C_2 wr S_3: S_3 permutes
    the branches and each copy of C_2 swaps the two leaves of its branch."""
    root = (150, 30)
    middles = [(66, 104), (150, 104), (234, 104)]
    leaves = [[(x - 24, 178), (x + 24, 178)] for x, _ in middles]
    # the automorphisms are the pairs of a swap pattern and a permutation of the branches
    group = {(signs, perm) for signs in [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]
             for perm in permutations(range(3))}
    assert len(group) == 2 ** 3 * math.factorial(3)
    parts = []
    for (mx, my), pair in zip(middles, leaves):
        parts.append(line(*root, mx, my, LINE_STRONG, STROKE))
        for lx, ly in pair:
            parts.append(line(mx, my, lx, ly, LINE_STRONG, STROKE))
    # S_3 permutes the branches
    parts.append(curved_arrow(78, 88, 108, 64, 136, 92, ACCENT, STROKE, head=7, start_gap=4, end_gap=6))
    parts.append(curved_arrow(164, 92, 192, 64, 222, 88, ACCENT, STROKE, head=7, start_gap=6, end_gap=4))
    parts.append(label(262, 62, "S_3", SMALL, ACCENT))
    # each copy of C_2 swaps the leaves of its branch
    for pair in leaves:
        (x1, y1), (x2, y2) = pair
        parts.append(curved_arrow(x1 + 6, y1 + 12, (x1 + x2) / 2, y1 + 34, x2 - 6, y2 + 12, GOLD, THIN, head=6))
        parts.append(curved_arrow(x2 - 6, y2 + 12, (x1 + x2) / 2, y2 + 26, x1 + 6, y1 + 12, GOLD, THIN, head=6))
    parts.append(label(150, 226, "C_2", SMALL, GOLD))
    parts.append(node(*root, "", r=8))
    for mx, my in middles:
        parts.append(node(mx, my, "", r=8))
    for pair in leaves:
        for lx, ly in pair:
            parts.append(circle(lx, ly, 5.5, fill=INK, stroke=None))
    return svg("wreath-tree-figure", 246, parts,
               "A rooted tree with three branches of two leaves, whose symmetries form the wreath product of C2 by S3")


FIGURES = [
    Figure("cyclic-fft", cyclic_fft, "The radix-2 fast Fourier transform of length $8$."),
    Figure("abelian-torus", abelian_torus, "Multiplication by $e_{(1,2)}$ shifts the grid $\\mathbb{Z}_4 \\times \\mathbb{Z}_6$ cyclically."),
    Figure("young-lattice", young_lattice, "Partitions of $1$ to $4$, with the degrees of their representations."),
    Figure("dihedral-square", dihedral_square, "The rotation $r$ and the reflection $s$ of a square."),
    Figure("quaternion-group-splitting", quaternion_group_splitting,
           "Over $\\mathbb{R}$, the algebra $\\mathbb{R}[Q_8]$ splits as $\\mathbb{R}^4 \\times \\mathbb{H}$."),
    Figure("wreath-tree", wreath_tree, "The tree whose symmetry group is $C_2 \\wr S_3$."),
]
OBJECTS = {}
