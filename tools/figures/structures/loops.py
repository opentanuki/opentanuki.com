"""Figures of the loops share: loops, quasigroups, magmas, semigroups, monoids, quandles, and racks."""

import itertools
import math

from ..draw import (ACCENT, BG, GOLD, GREEN, INK, LINE, LINE_STRONG, MUTED, NODE, PANEL, PANEL_STRONG, SMALL,
                    STROKE, LABEL, NOTE, arrow, arrowhead, circle, curved_arrow, label, line, note, path, polar, rect, svg)
from ..registry import Figure

# the colours of the table entries, one per element
_PALETTE = [ACCENT, GOLD, GREEN, "#c79ad6", "#e39a8f", "#7fb8d9"]


def _table(entries, x0, y0, cell, header, colors, title, name, size=15):
    """An operation table with a header row and column, the entry in row i and column j being entries[i][j]."""
    n = len(entries)
    return svg(name, y0 * 2 + (n + 1) * cell, _table_parts(entries, x0, y0, cell, header, colors, size), title)


def _table_parts(entries, x0, y0, cell, header, colors, size=15):
    """The cells and labels of an operation table, for figures that add more below it."""
    n = len(entries)
    parts = []
    for r in range(n + 1):
        for c in range(n + 1):
            x, y = x0 + c * cell, y0 + r * cell
            if r == 0 or c == 0:
                parts.append(rect(x, y, cell, cell, fill=PANEL_STRONG, stroke=LINE, width=1))
                text = "·" if r == c == 0 else header[(c or r) - 1]
                parts.append(label(x + cell / 2, y + cell / 2, text, size + (4 if r == c == 0 else 0), GOLD))
            else:
                v = entries[r - 1][c - 1]
                parts.append(rect(x, y, cell, cell, fill=colors[v], stroke=LINE, width=1, fill_opacity=0.32))
                parts.append(label(x + cell / 2, y + cell / 2, header[v], size, INK))
    return parts


def loop_of_order_five():
    """A loop of order five that is not a group, whose Latin square has the identity in its first row and column."""
    table = [[0, 1, 2, 3, 4], [1, 0, 3, 4, 2], [2, 3, 4, 0, 1], [3, 4, 1, 2, 0], [4, 2, 0, 1, 3]]
    return _table(table, 45, 15, 35, ["e", "a", "b", "c", "d"], _PALETTE, "The Latin square of a loop of order five",
                  "loop-five-figure")


def chein_loop_d3():
    """The multiplication table of the Chein loop M(S_3, 2) of order twelve, shaded by the two cosets."""
    def dmul(x, y):
        (s, i), (t, j) = x, y
        return [(0, (i + j) % 3), (1, (j - i) % 3), (1, (i + j) % 3), (0, (j - i) % 3)][2 * s + t]

    def dinv(x):
        return (0, (-x[1]) % 3) if x[0] == 0 else x
    group = [(0, i) for i in range(3)] + [(1, i) for i in range(3)]

    def cmul(x, y):
        (a, u), (b, v) = x, y
        if not u and not v:
            return (dmul(a, b), 0)
        if not u and v:
            return (dmul(b, a), 1)
        if u and not v:
            return (dmul(a, dinv(b)), 1)
        return (dmul(dinv(b), a), 0)
    elements = [(g, 0) for g in group] + [(g, 1) for g in group]
    index = {x: k for k, x in enumerate(elements)}
    cell, x0, y0 = 19, 36, 18
    parts = []
    for i, x in enumerate(elements):
        for j, y in enumerate(elements):
            k = index[cmul(x, y)]
            color = ACCENT if k < 6 else GOLD
            shade = 0.25 + 0.6 * ((k % 6) / 5)
            parts.append(rect(x0 + j * cell + 1, y0 + i * cell + 1, cell - 2, cell - 2, fill=color, stroke=None,
                              radius=2, fill_opacity=shade))
    side = 12 * cell
    parts.append(line(x0 + 6 * cell, y0 - 4, x0 + 6 * cell, y0 + side + 4, INK, 1.2))
    parts.append(line(x0 - 4, y0 + 6 * cell, x0 + side + 4, y0 + 6 * cell, INK, 1.2))
    parts.append(label(x0 - 14, y0 + 3 * cell, "G", SMALL, ACCENT))
    parts.append(label(x0 - 14, y0 + 9 * cell, "Gu", SMALL, GOLD))
    parts.append(label(x0 + 3 * cell, y0 + side + 16, "G", SMALL, ACCENT))
    parts.append(label(x0 + 9 * cell, y0 + side + 16, "Gu", SMALL, GOLD))
    return svg("chein-loop-figure", y0 + side + 30, parts,
               "The multiplication table of the Chein loop of the symmetric group S3, in two cosets")


def fano_steiner():
    """The Fano plane as a Steiner triple system on the points 1 to 7, with the product xy of two points on a line."""
    cx, cy, R = 150, 132, 104
    corner = {1: polar(cx, cy, R, -90), 2: polar(cx, cy, R, 150), 4: polar(cx, cy, R, 30)}
    pos = dict(corner)
    for a, b in ((1, 2), (2, 4), (1, 4)):
        (x1, y1), (x2, y2) = corner[a], corner[b]
        pos[a ^ b] = ((x1 + x2) / 2, (y1 + y2) / 2)
    pos[7] = (cx, cy)
    parts = [circle(cx, cy, R / 2, fill="none", stroke=ACCENT, width=STROKE)]
    for a, b in ((1, 2), (2, 4), (1, 4)):
        parts.append(line(*pos[a], *pos[b], ACCENT, STROKE))
    for a in (1, 2, 4):
        parts.append(line(*pos[a], *pos[7 ^ a], ACCENT, STROKE))
    # one block highlighted, with its product rule
    parts.append(line(*pos[1], *pos[2], GOLD, 3.2))
    for k, (x, y) in sorted(pos.items()):
        highlight = k in (1, 2, 3)
        parts.append(circle(x, y, 13, fill=PANEL, stroke=GOLD if highlight else NODE, width=1.6))
        parts.append(label(x, y, str(k), 15, INK))
    parts.append(label(150, 262, "1 · 2 = 3", 15, GOLD))
    return svg("fano-steiner-figure", 280, parts,
               "The Fano plane as a Steiner triple system, in which two points multiply to the third point of "
               "their line")


def _tree(parts, x, y, spec, dx, dy, color=ACCENT, leaf_colors=None, shrink=0.55):
    """A binary tree for a bracketed word: spec is a letter or a pair (left, right, operation)."""
    if isinstance(spec, str):
        parts.append(label(x, y + 4, spec, 15, (leaf_colors or {}).get(spec, INK)))
        return
    left, right, op = spec
    parts.append(line(x, y, x - dx, y + dy - 8, color, 1.6))
    parts.append(line(x, y, x + dx, y + dy - 8, color, 1.6))
    parts.append(circle(x, y, 9, fill=PANEL_STRONG, stroke=color, width=1.4))
    parts.append(label(x, y, op, 13, INK))
    _tree(parts, x - dx, y + dy, left, dx * shrink, dy, color, leaf_colors, shrink)
    _tree(parts, x + dx, y + dy, right, dx * shrink, dy, color, leaf_colors, shrink)


def quasigroup_term():
    """The term (x_1 \\ x_2) / x_1 as a tree with the operations at its inner nodes."""
    parts = []
    _tree(parts, 150, 34, (("x_1", "x_2", "\\"), "x_1", "/"), 62, 58)
    parts.append(label(150, 196, "(x_1\\x_2)/x_1", 15, GOLD))
    return svg("quasigroup-term-figure", 214, parts,
               "A term in the product and the two divisions, drawn as a tree")


def bracketings():
    """The two bracketings (xx)x and x(xx) of three factors, different words of the free magma."""
    parts = []
    _tree(parts, 80, 34, (("x", "x", "·"), "x", "·"), 40, 52, ACCENT)
    _tree(parts, 220, 34, ("x", ("x", "x", "·"), "·"), 40, 52, GOLD)
    parts.append(label(80, 170, "(xx)x", 15, ACCENT))
    parts.append(label(150, 170, "≠", 18, INK))
    parts.append(label(220, 170, "x(xx)", 15, GOLD))
    return svg("bracketings-figure", 188, parts, "The two bracketings of a product of three factors in a free magma")


def rectangular_band():
    """The rectangular band of order six on I x Lambda with |I| = 2 and |Lambda| = 3, (i, l)(j, m) = (i, m)."""
    elements = [(i, l) for i in range(2) for l in range(3)]
    header = [f"{i + 1},{l + 1}" for i, l in elements]
    table = [[elements.index((x[0], y[1])) for y in elements] for x in elements]
    colors = [ACCENT, GOLD, GREEN, ACCENT, GOLD, GREEN]
    cell, x0, y0 = 32, 38, 14
    parts = []
    for r in range(7):
        for c in range(7):
            x, y = x0 + c * cell, y0 + r * cell
            if r == 0 or c == 0:
                parts.append(rect(x, y, cell, cell, fill=PANEL_STRONG, stroke=LINE, width=1))
                if r or c:
                    parts.append(label(x + cell / 2, y + cell / 2, header[(c or r) - 1], 13, GOLD))
            else:
                v = table[r - 1][c - 1]
                parts.append(rect(x, y, cell, cell, fill=colors[v], stroke=LINE, width=1,
                                  fill_opacity=0.22 if v < 3 else 0.5))
                parts.append(label(x + cell / 2, y + cell / 2, header[v], 13, INK))
    return svg("rectangular-band-figure", 2 * y0 + 7 * cell, parts,
               "The table of the rectangular band of order six, in which (i, l)(j, m) = (i, m)")


def dihedral_quandle():
    """The dihedral quandle of order five on a pentagon: right multiplication by 0 reflects x to -x."""
    cx, cy, R = 150, 124, 86
    pos = {k: polar(cx, cy, R, -90 + 72 * k) for k in range(5)}
    parts = [path("M" + " L".join(f"{pos[k][0]:.1f},{pos[k][1]:.1f}" for k in range(5)) + " z", LINE_STRONG, 1.2)]
    parts.append(line(cx, cy - R - 18, cx, cy + R * 0.85, MUTED, 1, dash="4 4"))
    for a, b in ((1, 4), (2, 3)):
        (x1, y1), (x2, y2) = pos[a], pos[b]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 + (18 if a == 1 else 22)
        parts.append(curved_arrow(x1, y1, mx, my, x2, y2, GOLD, 1.6, start_gap=16, end_gap=16))
        parts.append(curved_arrow(x2, y2, mx, my - 2 * (my - (y1 + y2) / 2), x1, y1, GOLD, 1.6, start_gap=16,
                                  end_gap=16))
    for k, (x, y) in pos.items():
        parts.append(circle(x, y, 14, fill=PANEL, stroke=GOLD if k == 0 else NODE, width=1.6))
        parts.append(label(x, y, str(k), 15, INK))
    parts.append(label(150, 250, "x ▷ 0 = −x", 15, GOLD))
    return svg("dihedral-quandle-figure", 268, parts,
               "Right multiplication by 0 in the dihedral quandle of order five, a reflection of the pentagon")


def alexander_quandle():
    """The Alexander quandle of Z/5 with phi(x) = 2x: right multiplication by 0 is phi, the four-cycle
    1 -> 2 -> 4 -> 3 -> 1 around the fixed point 0."""
    cx, cy, R = 150, 116, 86
    pos = {k: polar(cx, cy, R, -90 + 72 * k) for k in range(5)}
    parts = [path("M" + " L".join(f"{pos[k][0]:.1f},{pos[k][1]:.1f}" for k in range(5)) + " z", LINE, 1.0)]
    for a in (1, 2, 4, 3):
        b = 2 * a % 5
        (x1, y1), (x2, y2) = pos[a], pos[b]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        # bend each arrow towards the centre of the pentagon
        qx, qy = mx + 0.35 * (cx - mx), my + 0.35 * (cy - my)
        parts.append(curved_arrow(x1, y1, qx, qy, x2, y2, GOLD, 1.6, start_gap=17, end_gap=17))
    for k, (x, y) in pos.items():
        parts.append(circle(x, y, 14, fill=PANEL, stroke=GOLD if k == 0 else NODE, width=1.6))
        parts.append(label(x, y, str(k), 15, INK))
    parts.append(label(150, 232, "x ∗ 0 = 2x", 15, GOLD))
    return svg("alexander-quandle-figure", 250, parts,
               "Right multiplication by 0 in the Alexander quandle of the integers modulo 5 with phi(x) = 2x, "
               "the four-cycle 1, 2, 4, 3 around the fixed point 0")


def conjugation_quandle():
    """The conjugation quandle of S_3: right multiplication by (12) fixes e and (12) and swaps (13) with (23) and
    (123) with (132), within the three conjugacy classes."""
    pts = {"e": (40, 92), "(12)": (150, 34), "(13)": (110, 112), "(23)": (190, 112),
           "(123)": (260, 52), "(132)": (260, 132)}
    parts = [rect(16, 68, 48, 48, fill="none", stroke=LINE, width=1.0, radius=12, dash="4 4"),
             rect(82, 10, 136, 128, fill="none", stroke=LINE, width=1.0, radius=14, dash="4 4"),
             rect(230, 22, 60, 140, fill="none", stroke=LINE, width=1.0, radius=14, dash="4 4")]
    for u, v, bend in (("(13)", "(23)", 26), ("(123)", "(132)", -26)):
        (x1, y1), (x2, y2) = pts[u], pts[v]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        if y1 == y2:
            parts.append(curved_arrow(x1, y1, mx, my + bend, x2, y2, GOLD, 1.6, start_gap=20, end_gap=20))
            parts.append(curved_arrow(x2, y2, mx, my - bend, x1, y1, GOLD, 1.6, start_gap=20, end_gap=20))
        else:
            parts.append(curved_arrow(x1, y1, mx + bend, my, x2, y2, GOLD, 1.6, start_gap=20, end_gap=20))
            parts.append(curved_arrow(x2, y2, mx - bend, my, x1, y1, GOLD, 1.6, start_gap=20, end_gap=20))
    for name, (x, y) in pts.items():
        parts.append(rect(x - 22, y - 13, 44, 26, fill=PANEL, stroke=GOLD if name == "(12)" else NODE, width=1.6,
                          radius=13))
        parts.append(label(x, y, name, 14, INK))
    parts.append(label(150, 192, "a ◁ b = b^{−1}ab", 15, GOLD))
    return svg("conjugation-quandle-figure", 212, parts,
               "Right multiplication by the transposition (1 2) in the conjugation quandle of the symmetric group "
               "S_3, which swaps the other two transpositions and the two three-cycles")


def zorn_norm_one():
    """A Zorn vector matrix with the norm condition ab - u.v = 1 of the Paige loops."""
    parts = [path("M70,24 Q50,82 70,140", INK, 2), path("M230,24 Q250,82 230,140", INK, 2)]
    for x, y, spec, color in ((105, 52, "a", GOLD), (195, 52, "u", ACCENT), (105, 112, "v", ACCENT),
                              (195, 112, "b", GOLD)):
        parts.append(circle(x, y, 18, fill=color, stroke=color, width=1.2, fill_opacity=0.16))
        parts.append(label(x, y, spec, 20, INK))
    parts.append(label(150, 176, "ab − u·v = 1", 16, INK))
    parts.append(note(150, 204, "modulo ±1", 13, MUTED))
    return svg("zorn-norm-one-figure", 220, parts,
               "A Zorn vector matrix of norm one, an element of a Paige loop up to sign")


def code_loop_venn():
    """Three codewords x, y, z as overlapping sets, with the signs of square, commutator, and associator."""
    parts = []
    centers = {"x": (112, 92), "y": (188, 92), "z": (150, 156)}
    colors = {"x": ACCENT, "y": GOLD, "z": GREEN}
    for k, (x, y) in centers.items():
        parts.append(circle(x, y, 58, fill=colors[k], stroke=colors[k], width=1.4, fill_opacity=0.12))
    for k, (x, y) in centers.items():
        dx, dy = {"x": (-30, -26), "y": (30, -26), "z": (0, 36)}[k]
        parts.append(label(x + dx, y + dy, k, 18, colors[k]))
    rows = [("x^2 = (−1)^{|x|/4}", 236), ("[x, y] = (−1)^{|x∩y|/2}", 258), ("(x, y, z) = (−1)^{|x∩y∩z|}", 280)]
    for text, y in rows:
        parts.append(label(150, y, text, 14, INK))
    return svg("code-loop-figure", 296, parts,
               "Three codewords, whose weights and intersections give squares, commutators, and associators")


def young_tableau():
    """A semistandard Young tableau of shape (4, 2, 1) with entries at most 3, an element of a plactic monoid."""
    rows = [[1, 1, 2, 3], [2, 3], [3]]
    cell, x0, y0 = 40, 70, 22
    parts = []
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            x, y = x0 + c * cell, y0 + r * cell
            parts.append(rect(x, y, cell, cell, fill=_PALETTE[v - 1], stroke=INK, width=1.4, fill_opacity=0.25))
            parts.append(label(x + cell / 2, y + cell / 2, str(v), 18, INK))
    parts.append(note(150, y0 + 3 * cell + 30, "reading word 3 2 3 1 1 2 3", 13, MUTED))
    return svg("young-tableau-figure", y0 + 3 * cell + 48, parts,
               "A semistandard Young tableau of shape (4, 2, 1), an element of the plactic monoid on three letters")


# ---------------------------------------------------------------- semigroups and monoids

def _letter(x, y, ch, color, w=26):
    """A letter of a word in a rounded box whose left edge is at x and whose middle is at height y."""
    return rect(x, y - w / 2, w, w, fill=color, stroke=None, radius=4, fill_opacity=0.38) + label(x + w / 2, y, ch, 16, INK)


def words(monoid):
    """The words u = aba and v = bb and their product uv = ababb, coloured by the factor each letter comes from; the
    free monoid adds the empty word, its identity."""
    w, pitch, x0 = 26, 30, 104
    rows = [("u", "aba", [ACCENT] * 3, 30), ("v", "bb", [GOLD] * 2, 66), ("uv", "ababb", [ACCENT] * 3 + [GOLD] * 2, 116)]
    parts = [line(x0 - 44, 90, x0 + 5 * pitch + 6, 90, LINE_STRONG, 1.2)]
    for name, word, colors, y in rows:
        parts.append(label(x0 - 18, y, name, LABEL, MUTED, anchor="end"))
        parts += [_letter(x0 + k * pitch, y, ch, color, w) for k, (ch, color) in enumerate(zip(word, colors))]
    height = 146
    if monoid:
        y = 166
        parts.append(label(x0 - 18, y, "1", LABEL, MUTED, anchor="end"))
        parts.append(rect(x0, y - w / 2, w, w, fill="none", stroke=LINE_STRONG, width=1.2, radius=4, dash="3 3"))
        parts.append(note(x0 + w + 12, y, "the empty word", NOTE, MUTED, anchor="start"))
        height = 196
    kind = "monoid" if monoid else "semigroup"
    return svg("words-figure", height, parts,
               f"Two words of the free {kind} and their product, the words written one after the other")


def bicyclic():
    """The elements q^a p^b of the bicyclic monoid on a grid, a to the right and b upwards, and the path of the product
    qp^2 . q^3p = q^2p letter by letter: right multiplication by p raises b, and by q lowers b, or raises a at b = 0."""
    step, ox, oy = 40, 96, 164

    def at(a, b):
        return ox + a * step, oy - b * step

    def right(point, letter):
        a, b = point
        return (a, b + 1) if letter == "p" else (a, b - 1) if b else (a + 1, 0)
    factor, word = (1, 2), "qqqp"
    walk = [factor]
    for letter in word:
        walk.append(right(walk[-1], letter))
    assert walk[-1] == (2, 1)
    parts = []
    for a in range(5):
        parts.append(label(ox + a * step, oy + 22, "1" if a == 0 else "q" if a == 1 else f"q^{a}", SMALL, MUTED))
    for b in range(4):
        parts.append(label(ox - 26, oy - b * step, "1" if b == 0 else "p" if b == 1 else f"p^{b}", SMALL, MUTED))
    for a in range(5):
        for b in range(4):
            parts.append(circle(*at(a, b), 2.6, fill=MUTED, stroke=None))
    for (p0, p1, letter) in zip(walk, walk[1:], word):
        color = ACCENT if letter == "q" else GREEN
        (x1, y1), (x2, y2) = at(*p0), at(*p1)
        parts.append(arrow(x1, y1, x2, y2, color, 2, start_gap=8, end_gap=9, head=7))
        nx, ny = (0, -12) if y1 == y2 else (-11 if letter == "q" else 11, 0)
        parts.append(label((x1 + x2) / 2 + nx, (y1 + y2) / 2 + ny, letter, NOTE + 1, color))
    parts.append(circle(*at(*factor), 6, fill="none", stroke=INK, width=1.6))
    parts.append(circle(*at(*walk[-1]), 6, fill=GOLD, stroke=None))
    parts.append(label(ox + 2 * step, oy + 54, "qp^2 · q^3p = q^2p", LABEL, GOLD))
    return svg("bicyclic-figure", oy + 72, parts,
               "The elements q^a p^b of the bicyclic monoid on a grid, and the product of q p^2 and q^3 p traced "
               "letter by letter to q^2 p")


def _triple(x, y, names, colors, widths=None, h=28):
    """A triple drawn as a row of cells from the left edge x, centred at height y."""
    parts, widths = [], widths or [30] * len(names)
    for name, color, w in zip(names, colors, widths):
        parts.append(rect(x, y - h / 2, w, h, fill=color or PANEL_STRONG, stroke=LINE, width=1,
                          fill_opacity=0.4 if color else None))
        parts.append(label(x + w / 2, y, name, 15, INK))
        x += w
    return parts


def sandwich(brandt):
    """The product of two triples through the sandwich matrix P: the inner indices pick the entry of P that goes
    between the group elements. For the Brandt semigroup P is the identity matrix, so the product is zero unless the
    inner indices agree."""
    y1, cell = 34, 18
    rows, cols = (4, 4) if brandt else (3, 4)
    gx, gy = 150 - cols * cell / 2, 72
    y3 = gy + rows * cell + 52
    r, c = (1, 1) if brandt else (1, 2)
    if brandt:
        first, second, result = ["i", "g", "j"], ["k", "h", "l"], ["i", "gh", "l"]
    else:
        first, second, result = ["i", "g", "λ"], ["j", "h", "μ"], ["i", "gp_{λj}h", "μ"]
    parts = _triple(24, y1, first, [ACCENT, None, GREEN]) + _triple(186, y1, second, [GREEN, None, GOLD])
    for i in range(rows):
        for j in range(cols):
            on = (i == j) if brandt else (i, j) == (r, c)
            parts.append(rect(gx + j * cell, gy + i * cell, cell, cell, fill=GREEN if on else PANEL, stroke=LINE,
                              width=1, fill_opacity=(0.9 if (i, j) == (r, c) else 0.35) if on else None))
    parts.append(path(f"M{gx - 4:.1f},{gy - 2:.1f} h-3 v{rows * cell + 4:.1f} h3", LINE_STRONG, 1.2))
    parts.append(path(f"M{gx + cols * cell + 4:.1f},{gy - 2:.1f} h3 v{rows * cell + 4:.1f} h-3", LINE_STRONG, 1.2))
    # the third index of the first triple picks the row, the first index of the second triple the column
    parts.append(curved_arrow(99, y1 + 14, 99, gy + (r + 0.5) * cell, gx - 9, gy + (r + 0.5) * cell, GREEN, 1.3,
                              head=6))
    parts.append(curved_arrow(201, y1 + 14, gx + (c + 0.5) * cell, y1 + 22, gx + (c + 0.5) * cell, gy - 4, GREEN, 1.3,
                              head=6))
    parts.append(label(150, gy + rows * cell + 14, "P = I" if brandt else "P", SMALL, MUTED))
    widths = [30, 64 if brandt else 96, 30]
    parts += _triple(150 - sum(widths) / 2, y3, result, [ACCENT, None, GOLD], widths)
    height = y3 + 24
    if brandt:
        parts.append(label(150, y3 + 30, "\\rm{and }0\\rm{ when }j ≠ k", SMALL, MUTED))
        height = y3 + 48
        title = "The product of two elements of a Brandt semigroup through the identity matrix, zero unless j = k"
    else:
        title = "The product of two triples of a Rees matrix semigroup through the entry p of the sandwich matrix P"
    return svg("sandwich-figure", height, parts, title)


def semilattice():
    """A meet semilattice of seven elements with no greatest element, two elements x and y, and their meet, the
    greatest of their common lower bounds."""
    pos = {"0": (150, 188), "a": (108, 140), "b": (206, 140), "c": (66, 90), "d": (134, 90), "e": (194, 90),
           "f": (100, 40)}
    edges = [("0", "a"), ("0", "b"), ("a", "c"), ("a", "d"), ("a", "e"), ("b", "e"), ("c", "f"), ("d", "f")]
    below = {k: {k} for k in pos}
    for _ in pos:
        for lo, hi in edges:
            below[hi] |= below[lo]
    x, y = "c", "e"
    common = below[x] & below[y]
    meet = next(m for m in common if below[m] == common)
    assert meet == "a"
    parts = []
    for lo, hi in edges:
        hot = (lo, hi) in ((meet, x), (meet, y))
        parts.append(line(*pos[lo], *pos[hi], GOLD if hot else LINE_STRONG, 2.2 if hot else 1.4))
    for k, (px, py) in pos.items():
        if k in (x, y):
            parts.append(circle(px, py, 8, fill=PANEL_STRONG, stroke=ACCENT, width=2))
        elif k in common:
            parts.append(circle(px, py, 8 if k == meet else 6, fill=BG, stroke=None))
            parts.append(circle(px, py, 8 if k == meet else 6, fill=GOLD, stroke=None,
                                fill_opacity=1 if k == meet else 0.5))
        else:
            parts.append(circle(px, py, 6, fill=PANEL, stroke=NODE, width=1.4))
    parts += [label(pos[x][0] - 16, pos[x][1], "x", LABEL, ACCENT, anchor="end"),
              label(pos[y][0] + 16, pos[y][1], "y", LABEL, ACCENT, anchor="start"),
              label(pos[meet][0] - 16, pos[meet][1] + 2, "x ∧ y", LABEL, GOLD, anchor="end")]
    return svg("semilattice-figure", 212, parts,
               "The Hasse diagram of a semilattice of seven elements, with two elements x and y and their meet")


def partial_bijection():
    """The partial bijection sigma: 1 -> 2, 2 -> 4, 4 -> 3 of {1, 2, 3, 4}, its inverse, and sigma sigma^-1 sigma =
    sigma, each map drawn upwards from one row of points to the next."""
    sigma = {1: 2, 2: 4, 4: 3}
    inverse = {b: a for a, b in sigma.items()}
    pitch, gap, x0, x1 = 26, 46, 36, 210
    ys = [176 - gap * k for k in range(4)]

    def maps(x, y_low, mapping, color):
        return [arrow(x + (a - 1) * pitch, y_low, x + (b - 1) * pitch, y_low - gap, color, 2, start_gap=5, end_gap=6,
                      head=6) for a, b in mapping.items()]
    parts = []
    for k, (mapping, color, name) in enumerate(((sigma, ACCENT, "σ"), (inverse, GOLD, "σ^{−1}"), (sigma, ACCENT, "σ"))):
        parts += maps(x0, ys[k], mapping, color)
        parts.append(label(x0 + 3 * pitch + 18, ys[k] - gap / 2, name, LABEL, color, anchor="start"))
    for y in ys:
        parts += [circle(x0 + i * pitch, y, 3.2, fill=INK, stroke=None) for i in range(4)]
    mid = (ys[1] + ys[2]) / 2
    parts.append(label(182, mid, "=", 24, INK))
    parts += maps(x1, mid + gap / 2, sigma, ACCENT)
    for y in (mid + gap / 2, mid - gap / 2):
        parts += [circle(x1 + i * pitch, y, 3.2, fill=INK, stroke=None) for i in range(4)]
    parts.append(label(x1 + 1.5 * pitch, mid + gap / 2 + 22, "σ", LABEL, ACCENT))
    return svg("partial-bijection-figure", 196, parts,
               "A partial bijection of four points, its inverse, and the composite of sigma, its inverse, and sigma, "
               "which is sigma")


# ---------------------------------------------------------------- loops and quasigroups

def cml_cube():
    """The free commutative Moufang loop F_3 of exponent three, of order 81, over the cube F_3^3 of the cosets of its
    centre Z = {1, t, t^2}, where t := (x, y, z) is the associator of the generators, defined by (xy)z = (x(yz))t.

    In the model on F_3^4 with (u, s)(v, r) = (u + v, s + r + (u_3 - v_3)(u_1 v_2 - u_2 v_1)), which is
    commutative, Moufang, of exponent three, and generated by x, y, z, every associator is t^det(u, v, w); each point
    of the cube is drawn as its coset of three elements."""
    ex, ey, ez = (46, 0), (0, -44), (26, -19)
    ox, oy = 72, 170

    def at(a, b, c):
        return ox + a * ex[0] + b * ey[0] + c * ez[0], oy + a * ex[1] + b * ey[1] + c * ez[1]
    parts = []
    for a, b, c in itertools.product(range(3), repeat=3):
        for d in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
            q = (a + d[0], b + d[1], c + d[2])
            if max(q) < 3:
                parts.append(line(*at(a, b, c), *at(*q), LINE, 0.9))
    colors = {"x": ACCENT, "y": GOLD, "z": GREEN}
    for name, d in zip("xyz", ((1, 0, 0), (0, 1, 0), (0, 0, 1))):
        parts.append(arrow(*at(0, 0, 0), *at(*d), colors[name], 2.4, start_gap=7, end_gap=8, head=8))
    for a, b, c in itertools.product(range(3), repeat=3):
        x, y = at(a, b, c)
        for k in range(3):
            px, py = polar(x, y, 4.2, -90 + 120 * k)
            parts.append(circle(px, py, 1.8, fill=INK if (a, b, c) == (0, 0, 0) else MUTED, stroke=None))
    (xx, xy), (yx, yy), (zx, zy) = at(1, 0, 0), at(0, 1, 0), at(0, 0, 1)
    parts += [label(xx - 2, xy + 18, "x", LABEL, ACCENT), label(yx - 16, yy + 2, "y", LABEL, GOLD),
              label(zx - 12, zy - 10, "z", LABEL, GREEN)]
    parts.append(label(150, oy + 34, "(xy)z = (x(yz))t,  t^3 = 1", SMALL + 1, INK))
    return svg("cml-cube-figure", oy + 50, parts,
               "The 81 elements of the free commutative Moufang loop of exponent three on x, y, z, in 27 cosets of its "
               "centre, a cube over the field with three elements")


def bol_identity():
    """The right Bol identity ((zx)y)x = z((xy)x) as two trees, and the exponent two of B_96."""
    colors = {"x": GOLD, "y": ACCENT, "z": GREEN}
    parts = []
    _tree(parts, 84, 30, ((("z", "x", "∘"), "y", "∘"), "x", "∘"), 38, 46, LINE_STRONG, colors, 0.5)
    _tree(parts, 216, 30, ("z", (("x", "y", "∘"), "x", "∘"), "∘"), 38, 46, LINE_STRONG, colors, 0.5)
    parts.append(label(150, 128, "=", 26, INK))
    parts.append(label(150, 196, "x ∘ x = 1", SMALL + 1, MUTED))
    return svg("bol-identity-figure", 214, parts,
               "The right Bol identity, the product of z, x, y, x bracketed from the left equal to z times (xy)x, "
               "drawn as two trees")


def affine_quasigroup():
    """The table of the affine quasigroup on Z/5 with x . y := 2x + 3y + 1, a Latin square."""
    n, (a, b, c) = 5, (2, 3, 1)
    table = [[(a * x + b * y + c) % n for y in range(n)] for x in range(n)]
    assert all(sorted(row) == list(range(n)) for row in table) and all(sorted(col) == list(range(n)) for col in zip(*table))
    cell, x0, y0 = 32, 54, 12
    parts = _table_parts(table, x0, y0, cell, [str(k) for k in range(n)], _PALETTE)
    parts.append(label(150, y0 + (n + 1) * cell + 24, "x · y = 2x + 3y + 1", LABEL, GOLD))
    return svg("affine-quasigroup-figure", y0 + (n + 1) * cell + 42, parts,
               "The table of the affine quasigroup on the integers modulo 5 with x times y equal to 2x + 3y + 1")


# ---------------------------------------------------------------- racks and quandles

def crossing(incoming, over, outgoing, formula=None):
    """A crossing of a knot diagram: the under-arc passes below the oriented over-arc and changes its label by the
    operation, from incoming to outgoing."""
    cx, cy, half = 150, 96, 64
    parts = []
    # the under-arc, broken where it passes below
    ux, uy = 1 / math.sqrt(2), 1 / math.sqrt(2)
    gap = 15
    parts.append(line(cx - half, cy - half, cx - gap * ux, cy - gap * uy, ACCENT, 3.2, cap="round"))
    parts.append(line(cx + gap * ux, cy + gap * uy, cx + half, cy + half, GREEN, 3.2, cap="round"))
    # the over-arc, oriented upwards to the right
    parts.append(line(cx - half, cy + half, cx + half - 6, cy - half + 6, GOLD, 3.2, cap="round"))
    parts.append(arrowhead(cx + half + 3, cy - half - 3, -math.pi / 4, GOLD, 13))
    parts += [label(cx - half - 8, cy - half - 4, incoming, LABEL, ACCENT, anchor="end"),
              label(cx + half + 10, cy - half + 8, over, LABEL, GOLD, anchor="start"),
              label(cx + half - 6, cy + half + 22, outgoing, LABEL, GREEN)]
    height = cy + half + 40
    if formula:
        parts.append(label(150, cy + half + 54, formula, LABEL, INK))
        height = cy + half + 72
    return svg("crossing-figure", height, parts,
               f"A crossing of a knot diagram: the arc {incoming} passes under the arc {over} and comes out as {outgoing}")


FIGURES = [
    Figure("loop-of-order-five", loop_of_order_five, "A loop of order five that is not a group."),
    Figure("chein-loop-table", chein_loop_d3, "The Chein loop of $S_3$, a group and its second coset."),
    Figure("fano-steiner", fano_steiner, "The Fano plane as a Steiner triple system."),
    Figure("quasigroup-term", quasigroup_term, "A term in the product and both divisions."),
    Figure("bracketings", bracketings, "Two bracketings of three factors in a free magma."),
    Figure("rectangular-band", rectangular_band, "The rectangular band of order six."),
    Figure("dihedral-quandle", dihedral_quandle, "Right multiplication by $0$ in the dihedral quandle of order five."),
    Figure("alexander-quandle", alexander_quandle,
           "Right multiplication by $0$ in $\\mathrm{Alex}(\\mathbb{Z}/5, \\varphi)$ with $\\varphi(x) = 2x$."),
    Figure("conjugation-quandle", conjugation_quandle,
           "Right multiplication by $(1\\,2)$ in the conjugation quandle of $S_3$."),
    Figure("zorn-norm-one", zorn_norm_one, "A Zorn vector matrix of norm one, up to sign."),
    Figure("code-loop-venn", code_loop_venn, "Codeword intersections give the squares, commutators, and associators."),
    Figure("young-tableau", young_tableau, "A semistandard Young tableau on three letters."),
    Figure("free-semigroup-words", lambda: words(False), "Nonempty words multiply by concatenation."),
    Figure("free-monoid-words", lambda: words(True), "Words multiply by concatenation, with the empty word as identity."),
    Figure("bicyclic-grid", bicyclic, "The elements $q^ap^b$, and the product $qp^2 \\cdot q^3p = q^2p$."),
    Figure("rees-sandwich", lambda: sandwich(False),
           "The sandwich product $(i, g, \\lambda)(j, h, \\mu) = (i, gp_{\\lambda j}h, \\mu)$."),
    Figure("brandt-sandwich", lambda: sandwich(True), "The sandwich product through the identity matrix, zero unless $j = k$."),
    Figure("semilattice-meet", semilattice, "Two elements of a semilattice and their meet $x \\wedge y$."),
    Figure("partial-bijection", partial_bijection, "A partial bijection $\\sigma$, its inverse, and $\\sigma\\sigma^{-1}\\sigma = \\sigma$."),
    Figure("cml-cube", cml_cube, "The $81$ elements of $F_3$ in $27$ cosets of its center."),
    Figure("bol-identity", bol_identity, "The right Bol identity $((zx)y)x = z((xy)x)$, and $x \\circ x = 1$."),
    Figure("affine-quasigroup-table", affine_quasigroup, "The affine quasigroup $x \\cdot y = 2x + 3y + 1$ on $\\mathbb{Z}/5$."),
    Figure("free-quandle-crossing", lambda: crossing("x", "y", "x ▷ y", "x ▷ y = y^{−1}xy"),
           "Under the arc $y$, the arc $x$ becomes $x \\triangleright y = y^{-1}xy$."),
    Figure("free-rack-crossing", lambda: crossing("(a, w)", "(b, v)", "(a, wv^{−1}bv)"),
           "Under the arc $(b, v)$, the arc $(a, w)$ becomes $(a, wv^{-1}bv)$."),
]

FAMILIES = {
    "loops-and-quasigroups": "loop-of-order-five",
    "moufang-loops": "chein-loop-table",
    "steiner-loops-and-quasigroups": "fano-steiner",
    "free-loops-and-quasigroups": "quasigroup-term",
    "magmas-semigroups-and-quandles": "bracketings",
    "semigroups-and-monoids": "rectangular-band",
    "quandles-and-racks": "dihedral-quandle",
    "magma-algebras": "bracketings",
}

OBJECTS = {
    "paige-loops": "zorn-norm-one", "paige-loop-algebras": "zorn-norm-one",
    "chein-loops": "chein-loop-table", "chein-loop-algebras": "chein-loop-table",
    "code-loops": "code-loop-venn", "code-loop-algebras": "code-loop-venn",
    "parker-loop": "code-loop-venn", "parker-loop-algebra": "code-loop-venn",
    "steiner-loops": "fano-steiner", "steiner-loop-algebras": "fano-steiner",
    "steiner-quasigroups": "fano-steiner", "steiner-quasigroup-algebras": "fano-steiner",
    "free-loops": "quasigroup-term", "free-quasigroups": "quasigroup-term",
    "free-magmas": "bracketings", "free-magma-algebras": "bracketings", "truncated-free-magma-algebras": "bracketings",
    "rectangular-bands": "rectangular-band",
    "plactic-monoids": "young-tableau", "plactic-monoid-algebras": "young-tableau",
    "dihedral-quandles": "dihedral-quandle", "dihedral-quandle-algebras": "dihedral-quandle",
    "alexander-quandle-algebras": "alexander-quandle", "conjugation-quandle-algebras": "conjugation-quandle",
    "free-monoids": "free-monoid-words", "free-semigroups": "free-semigroup-words", "bicyclic-monoid": "bicyclic-grid",
    "rees-matrix-semigroups": "rees-sandwich", "brandt-semigroups": "brandt-sandwich",
    "semilattices": "semilattice-meet", "inverse-semigroups": "partial-bijection",
    "free-commutative-moufang-loops-exponent-3": "cml-cube", "octavian-unit-loop": "rings-e8",
    "simple-bol-loop-order-96": "bol-identity", "affine-quasigroups": "affine-quasigroup-table",
    "free-racks": "free-rack-crossing", "free-quandles": "free-quandle-crossing",
}
