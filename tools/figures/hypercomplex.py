"""Figures of the Cayley-Dickson algebras and their relatives, computed from the catalogue's definitions."""

import math

from .draw import (ACCENT, BG, LABEL, GOLD, INK, LINE, MUTED, PANEL, PANEL_STRONG, SMALL, STROKE, arrow, arrowhead, circle,
                   grid, icon, label, line, node, note, polar, rect, svg)


def cd_sign(n, i, j):
    """The sign s in e_i e_j = s e_(i xor j) in the Cayley-Dickson algebra A_n.

    It follows the doubling (a, b)(c, d) := (ac - conj(d) b, da + b conj(c)) of the catalogue record, where e_i
    of A_(n-1) gives e_i := (e_i, 0) and e_(2^(n-1) + i) := (0, e_i) in A_n."""
    if n == 0:
        return 1
    half = 1 << (n - 1)
    if i < half and j < half:
        return cd_sign(n - 1, i, j)
    if i < half:
        # (e_i, 0)(0, e_j') = (0, e_j' e_i)
        return cd_sign(n - 1, j - half, i)
    if j < half:
        # (0, e_i')(e_j, 0) = (0, e_i' conj(e_j))
        return (1 if j == 0 else -1) * cd_sign(n - 1, i - half, j)
    # (0, e_i')(0, e_j') = (-conj(e_j') e_i', 0)
    return -(1 if j == half else -1) * cd_sign(n - 1, j - half, i - half)


# ---------------------------------------------------------------- the doubling tower

TOWER = ["ℝ", "ℂ", "ℍ", "𝕆", "𝕊", "𝕋"]


def doubling_tower():
    """Rows of 2^n cells for n = 0, ..., 5, each split into the old half (a, 0) and the new half (0, b)."""
    left, pitch, cell_h, row_gap = 60, 7.25, 18, 14
    parts, y = [], 12
    for n, symbol in enumerate(TOWER):
        parts.append(label(16, y + cell_h / 2, symbol, size=18, color=INK, anchor="middle"))
        parts.append(note(40, y + cell_h / 2, str(2 ** n), size=SMALL, color=MUTED))
        size = 2 ** n
        for i in range(size):
            # the identity in gold, the basis of the previous algebra in solid blue, the new half lighter
            fill, opacity = (GOLD, 1) if i == 0 else (ACCENT, 1 if i < size // 2 or n == 0 else 0.45)
            parts.append(rect(left + i * pitch, y, pitch - 1.3, cell_h, fill=fill, stroke=None, radius=1.2,
                              fill_opacity=opacity))
        y += cell_h + row_gap
    return svg("doubling-tower", y - row_gap + 12, parts,
               "The Cayley-Dickson tower from the real numbers to the trigintaduonions, with the dimension doubling "
               "at each step")


def doubling_tower_icon():
    parts = []
    for n in range(5):
        width = 2.6 * 2 ** n
        parts.append(rect(4, 5 + n * 8.4, min(width, 40), 5.6, fill=GOLD if n == 0 else ACCENT, stroke=None, radius=1,
                          fill_opacity=1 if n < 4 else 0.7))
    return icon(parts)


# ---------------------------------------------------------------- the Fano plane

def fano_lines():
    """The seven cyclic triples (a, b, c) with e_a e_b = e_c in the octonions A_3, each starting at its least index."""
    triples = set()
    for a in range(1, 8):
        for b in range(1, 8):
            c = a ^ b
            if a != b and cd_sign(3, a, b) == 1 and cd_sign(3, b, c) == 1 and cd_sign(3, c, a) == 1:
                rotations = [(a, b, c), (b, c, a), (c, a, b)]
                triples.add(min(rotations))
    assert len(triples) == 7
    # distinct imaginary units anticommute, so reading a line against its arrows changes the sign
    assert all(cd_sign(3, a, b) == -cd_sign(3, b, a) for a in range(1, 8) for b in range(1, 8) if a != b)
    return sorted(triples)


def fano_plane():
    """The vertices e_1, e_2, e_4 span a triangle, the midpoints carry e_3, e_5, e_6, and e_7 sits at the centre."""
    cx, cy, R = 150, 140, 112
    corners = {1: polar(cx, cy, R, -90), 2: polar(cx, cy, R, 150), 4: polar(cx, cy, R, 30)}
    position = dict(corners)
    for a, b in ((1, 2), (2, 4), (1, 4)):
        (x1, y1), (x2, y2) = corners[a], corners[b]
        position[a ^ b] = ((x1 + x2) / 2, (y1 + y2) / 2)
    position[7] = (cx, cy)
    inner = R / 2
    lines = fano_lines()
    parts = []
    for triple in lines:
        cyclic = {triple[k]: triple[(k + 1) % 3] for k in range(3)}
        if set(triple) == {3, 5, 6}:
            # the inscribed circle, with an arrow on each arc in the direction of the triple
            parts.append(circle(cx, cy, inner, fill="none", stroke=ACCENT, width=STROKE))
            for a in triple:
                b = cyclic[a]
                a1 = math.degrees(math.atan2(position[a][1] - cy, position[a][0] - cx))
                a2 = math.degrees(math.atan2(position[b][1] - cy, position[b][0] - cx))
                turn = (a2 - a1) % 360
                # on the arc of 120 degrees from a to b, clear of the median that crosses its middle
                middle = a1 + (38 if turn < 180 else -38)
                x, y = polar(cx, cy, inner, middle)
                tangent = math.radians(middle + (90 if turn < 180 else -90))
                parts.append(arrowhead(x + 4 * math.cos(tangent), y + 4 * math.sin(tangent), tangent, ACCENT, 9))
            continue
        # a straight line: its middle point is the one between the other two
        ends = [p for p in triple if not _between(position, p, triple)]
        mid = next(p for p in triple if p not in ends)
        start, end = ends
        if cyclic[start] != mid:
            start, end = end, start
        (x1, y1), (xm, ym), (x2, y2) = position[start], position[mid], position[end]
        parts.append(line(x1, y1, x2, y2, ACCENT, STROKE))
        for (ax, ay), (bx, by) in (((x1, y1), (xm, ym)), ((xm, ym), (x2, y2))):
            angle = math.atan2(by - ay, bx - ax)
            tip = 0.5 + 9 / 2 / math.hypot(bx - ax, by - ay)
            parts.append(arrowhead(ax + (bx - ax) * tip, ay + (by - ay) * tip, angle, ACCENT, 9))
    for k, (x, y) in sorted(position.items()):
        parts.append(node(x, y, f"e_{k}", r=15, size=15))
    return svg("fano-plane", 254, parts,
               "The Fano plane of the octonion units e1 to e7, with each line oriented by the cyclic order of its products")


def _between(position, p, triple):
    """Whether the point p lies between the other two points of a straight line."""
    others = [q for q in triple if q != p]
    (x, y), (x1, y1), (x2, y2) = position[p], position[others[0]], position[others[1]]
    return (x - x1) * (x - x2) + (y - y1) * (y - y2) < 0


# ---------------------------------------------------------------- sign patterns

def sign_grid(n):
    """The signs of e_i e_j in A_n as a 2^n by 2^n grid, plus in blue and minus in gold."""
    size = 2 ** n
    left, top, span = 34, 30, 252
    cell = span / size
    parts = [grid(left, top, size, size, cell,
                  lambda i, j: ACCENT if cd_sign(n, i, j) > 0 else GOLD, width=0.35 if size > 16 else 0.9)]
    # thin rules at the halves show the last doubling
    half = left + span / 2
    parts.append(line(half, top - 4, half, top + span + 4, BG, 2.2))
    parts.append(line(left - 4, top + span / 2, left + span + 4, top + span / 2, BG, 2.2))
    for k in (0, size // 2, size - 1):
        parts.append(note(left + (k + 0.5) * cell, top - 9, str(k), size=11))
        parts.append(note(left - 7, top + (k + 0.5) * cell, str(k), size=11, anchor="end"))
    parts.append(label(left + span * 0.75, top - 10, "e_j", size=SMALL, color=INK))
    parts.append(label(14, top + span * 0.75, "e_i", size=SMALL, color=INK))
    bottom = top + span + 16
    parts.append(rect(left + 54, bottom - 6, 12, 12, fill=ACCENT, stroke=None, radius=2))
    parts.append(label(left + 72, bottom, "+", size=SMALL, anchor="start"))
    parts.append(rect(left + 132, bottom - 6, 12, 12, fill=GOLD, stroke=None, radius=2))
    parts.append(label(left + 150, bottom, "−", size=SMALL, anchor="start"))
    names = {3: "octonion", 4: "sedenion", 5: "trigintaduonion"}
    return svg(f"sign-grid-{size}", bottom + 12, parts,
               f"The signs of the products of the {size} {names.get(n, 'Cayley-Dickson')} basis elements")


# ---------------------------------------------------------------- pentarnions and trionions

def pentarnion_product(u, v):
    """The product of two imaginary vectors u, v in the basis I, J, K, L, as (scalar, vector), from the record's formula."""
    w = lambda r, s: u[r] * v[s] - u[s] * v[r]
    scalar = -2 * sum(a * b for a, b in zip(u, v))
    cross = (w(1, 2) - w(1, 3) - w(2, 3), -w(0, 2) - w(0, 3) - w(2, 3), w(0, 1) - w(0, 3) - w(1, 3), w(0, 1) - w(0, 2) + w(1, 2))
    return scalar, cross


def pentarnion_arrows():
    """The ordered pairs (x, y) of distinct units with xy equal to the sum of the other two units."""
    units = [tuple(int(k == r) for k in range(4)) for r in range(4)]
    arrows = []
    for x in range(4):
        assert pentarnion_product(units[x], units[x]) == (-2, (0, 0, 0, 0))
        for y in range(4):
            if x != y:
                scalar, product = pentarnion_product(units[x], units[y])
                others = tuple(int(k not in (x, y)) for k in range(4))
                assert scalar == 0 and product in (others, tuple(-c for c in others))
                if product == others:
                    arrows.append((x, y))
    assert len(arrows) == 6
    return arrows


def pentarnion_units():
    """I, J, K on a triangle and L at its centre, with an arrow from x to y whenever xy is the sum of the other two."""
    cx, cy, R = 150, 128, 98
    names = ["I", "J", "K", "L"]
    position = {0: polar(cx, cy, R, -90), 1: polar(cx, cy, R, 30), 2: polar(cx, cy, R, 150), 3: (cx, cy)}
    parts = []
    for x, y in pentarnion_arrows():
        (x1, y1), (x2, y2) = position[x], position[y]
        color = GOLD if 3 in (x, y) else ACCENT
        parts.append(arrow(x1, y1, x2, y2, color, STROKE, start_gap=20, end_gap=20, head=9))
    for k, (x, y) in position.items():
        parts.append(node(x, y, names[k], r=17, size=17))
    return svg("pentarnion-units", 248, parts,
               "The four imaginary pentarnion units, with an arrow from x to y when xy is the sum of the other two units")


def trionion_table():
    """Products of 1, U, V, with the row element on the left, from the record's coordinate formula."""
    def product(x, y):
        a, b, c = x
        d, e, f = y
        return (a * d - 6 * b * e - 2 * c * f, a * e + b * d - 2 * b * f + 2 * c * e, a * f + c * d)

    names = ["1", "U", "V"]
    basis = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]

    def spec(vector):
        terms = []
        for coefficient, name in zip(vector, names):
            if coefficient:
                magnitude = abs(coefficient)
                body = name if name != "1" else ""
                text = (str(magnitude) if magnitude != 1 or not body else "") + body
                terms.append(("−" if coefficient < 0 else "+") + (text or "1"))
        joined = "".join(terms) or "0"
        return joined[1:] if joined.startswith("+") else joined

    cell, left, top = 62, 26, 14
    parts = []
    for r in range(4):
        for c in range(4):
            x, y = left + c * cell, top + r * cell * 0.62
            header = r == 0 or c == 0
            parts.append(rect(x, y, cell, cell * 0.62, fill=PANEL_STRONG if header else PANEL, stroke=LINE, width=1))
            if r == 0 and c == 0:
                text, color = "⋅", GOLD
            elif header:
                text, color = names[(c or r) - 1], GOLD
            else:
                text = spec(product(basis[r - 1], basis[c - 1]))
                color = INK
            parts.append(label(x + cell / 2, y + cell * 0.31, text, size=30 if r == c == 0 else 17, color=color))
    return svg("trionion-table", top * 2 + 4 * cell * 0.62, parts, "The products of the trionion basis elements 1, U, and V")


def quaternion_units():
    """The circle of i, j, k: the product of two consecutive units, in the direction of the arrows, is the third."""
    cx, cy, R = 150, 118, 82
    names = {"i": -90, "j": 30, "k": 150}
    parts = [circle(cx, cy, R, fill="none", stroke=ACCENT, width=STROKE)]
    for start, end in (("i", "j"), ("j", "k"), ("k", "i")):
        middle = (names[start] + ((names[end] - names[start]) % 360) / 2)
        x, y = polar(cx, cy, R, middle)
        tangent = math.radians(middle + 90)
        parts.append(arrowhead(x + 4 * math.cos(tangent), y + 4 * math.sin(tangent), tangent, ACCENT, 10))
    for name, angle in names.items():
        x, y = polar(cx, cy, R, angle)
        parts.append(node(x, y, name, r=18, size=19))
    parts.append(label(cx, cy, "ij = k", size=LABEL, color=MUTED))
    return svg("quaternion-units", 226, parts, "The quaternion units i, j, k on a circle, oriented by their products")


def quaternion_units_icon():
    parts = [circle(24, 25, 15, fill="none", stroke=ACCENT, width=2.4)]
    for angle in (-90, 30, 150):
        x, y = polar(24, 25, 15, angle)
        parts.append(circle(x, y, 5, fill=PANEL, stroke=GOLD, width=2))
    return icon(parts)
