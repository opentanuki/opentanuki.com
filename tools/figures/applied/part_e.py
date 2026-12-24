"""Figures of part e of the algebras added for applications: the fields and rings of cryptography and coding theory.

Each drawing checks the arithmetic it shows before drawing it, as the other figure modules do."""

import math

from ..registry import Figure
from ..draw import (ACCENT, GOLD, GREEN, INK, LABEL, LINE, LINE_STRONG, MUTED, NODE, PANEL, PANEL_STRONG, SMALL,
                    STROKE, THIN, GUIDE, arrow, circle, curved_arrow, label, line, node, note, path, polar, rect, svg)


# ---------------------------------------------------------------- the AES field

AES_POLYNOMIAL = 0x11B  # y^8 + y^4 + y^3 + y + 1


def _xtime(byte):
    """Multiplication by y in the AES field."""
    byte <<= 1
    return byte ^ AES_POLYNOMIAL if byte & 0x100 else byte


def aes_xtime():
    """Multiplication by y: the bits move one place up, and the bit of y^8 is added back at y^4, y^3, y and 1."""
    # the examples of FIPS 197: {57} y = {ae}, {ae} y = {47}, and y^8 = y^4 + y^3 + y + 1
    assert _xtime(0x57) == 0xAE and _xtime(0xAE) == 0x47 and _xtime(0x80) == 0x1B
    taps = [i for i in range(8) if 0x1B >> i & 1]
    assert taps == [0, 1, 3, 4]
    cell, left, top, bottom = 30, 38, 34, 122
    x_of = lambda i: left + (7 - i) * cell  # bit 7 on the left, bit 0 on the right
    parts = []
    for i in range(8):
        x = x_of(i)
        parts.append(rect(x, top, cell - 3, 26, fill=PANEL_STRONG, stroke=LINE_STRONG, radius=4))
        parts.append(label(x + (cell - 3) / 2, top + 13, f"b_{i}", SMALL, GOLD if i == 7 else INK))
        parts.append(rect(x, bottom, cell - 3, 26, fill=PANEL_STRONG, stroke=LINE_STRONG, radius=4))
        parts.append(note(x + (cell - 3) / 2, top - 12, f"y{''.join('⁰¹²³⁴⁵⁶⁷'[int(d)] for d in str(i))}"
                          if i > 1 else ("y" if i == 1 else "1"), size=11))
    # the shift: bit i moves to place i + 1
    for i in range(7):
        x1, x2 = x_of(i) + (cell - 3) / 2, x_of(i + 1) + (cell - 3) / 2
        parts.append(arrow(x1, top + 28, x2, bottom - 2, ACCENT, THIN, head=6))
    # the bit of y^8 leaves on the left and is added back at the taps
    x7 = x_of(7) + (cell - 3) / 2
    rail = bottom + 46
    parts.append(path(f"M{x7:.1f},{top + 26} C{left - 30:.1f},{top + 40} {left - 30:.1f},{rail:.1f} {left + 6:.1f},{rail:.1f}",
                      GOLD, STROKE))
    parts.append(line(left + 6, rail, x_of(0) + (cell - 3) / 2, rail, GOLD, STROKE))
    for i in taps:
        x = x_of(i) + (cell - 3) / 2
        parts.append(arrow(x, rail, x, bottom + 32, GOLD, STROKE, head=6))
        parts.append(circle(x, bottom + 13, 6.5, fill=GOLD, stroke=None, fill_opacity=0.25))
        parts.append(label(x, bottom + 13, "+", SMALL, GOLD))
    parts.append(label(150, rail + 18, "y^8 = y^4 + y^3 + y + 1", SMALL, GOLD))
    return svg("aes-xtime-figure", rail + 32, parts,
               "Multiplication by y in the AES field: the eight bits move one place up, and the bit that reaches "
               "y to the eighth is added back at y to the fourth, y cubed, y, and 1")


def aes_mixcolumns():
    """The circulant MixColumns matrix with first row ({02}, {03}, {01}, {01}) next to the column it multiplies."""
    row = [2, 3, 1, 1]
    matrix = [[row[(j - i) % 4] for j in range(4)] for i in range(4)]
    assert matrix == [[2, 3, 1, 1], [1, 2, 3, 1], [1, 1, 2, 3], [3, 1, 1, 2]]

    def gmul(a, b):
        r = 0
        while b:
            if b & 1:
                r ^= a
            a, b = _xtime(a), b >> 1
        return r

    # the inverse matrix has first row ({0e}, {0b}, {0d}, {09})
    inverse = [[[0x0E, 0x0B, 0x0D, 0x09][(j - i) % 4] for j in range(4)] for i in range(4)]
    for i in range(4):
        for j in range(4):
            entry = 0
            for k in range(4):
                entry ^= gmul(matrix[i][k], inverse[k][j])
            assert entry == (1 if i == j else 0)
    colors = {1: (LINE_STRONG, 0.55), 2: (ACCENT, 0.5), 3: (GOLD, 0.5)}
    cell, left, top = 40, 34, 22
    parts = [path(f"M{left - 6},{top - 4} Q{left - 16},{top + 2 * cell} {left - 6},{top + 4 * cell + 4}", INK, 1.6),
             path(f"M{left + 4 * cell + 6},{top - 4} Q{left + 4 * cell + 16},{top + 2 * cell} "
                  f"{left + 4 * cell + 6},{top + 4 * cell + 4}", INK, 1.6)]
    for i in range(4):
        for j in range(4):
            color, opacity = colors[matrix[i][j]]
            x, y = left + j * cell, top + i * cell
            parts.append(rect(x + 2, y + 2, cell - 4, cell - 4, fill=color, stroke=None, radius=5, fill_opacity=opacity))
            parts.append(note(x + cell / 2, y + cell / 2, f"{matrix[i][j]:02x}", size=SMALL, color=INK))
    vx = left + 4 * cell + 34
    parts.append(path(f"M{vx - 6},{top - 4} Q{vx - 14},{top + 2 * cell} {vx - 6},{top + 4 * cell + 4}", INK, 1.6))
    parts.append(path(f"M{vx + 34},{top - 4} Q{vx + 42},{top + 2 * cell} {vx + 34},{top + 4 * cell + 4}", INK, 1.6))
    for i in range(4):
        parts.append(label(vx + 14, top + i * cell + cell / 2, f"s_{i}", LABEL, INK))
    return svg("aes-mixcolumns-figure", top + 4 * cell + 20, parts,
               "The circulant MixColumns matrix with rows 02 03 01 01 rotated, multiplying the four bytes s0 to s3 "
               "of a column")


# ---------------------------------------------------------------- the GHASH field

def ghash_horner():
    """Y_i = (Y_(i-1) + X_i) H, starting from Y_0 = 0, so that Y_m = X_1 H^m + ... + X_m H."""
    # a check of Horner's rule over the integers, which has the same shape
    blocks, h = [3, 5, 7], 2
    y = 0
    for x in blocks:
        y = (y + x) * h
    assert y == sum(x * h ** (len(blocks) - i) for i, x in enumerate(blocks))
    parts = []
    mid, xs, box = 92, [50, 128, 226], 30
    parts.append(label(12, mid, "0", LABEL, MUTED))
    previous = 22
    for k, x in enumerate(xs):
        sub = ["1", "2", "m"][k]
        if k == 2:
            parts.append(note(previous + 4, mid, "⋯", size=18, color=MUTED, anchor="start"))
            previous += 30
        parts.append(arrow(previous, mid, x - 11, mid, LINE_STRONG, THIN, head=6))
        parts.append(circle(x, mid, 10, fill=PANEL_STRONG, stroke=ACCENT))
        parts.append(label(x, mid, "+", SMALL, ACCENT))
        parts.append(label(x, mid - 56, f"X_{sub}", LABEL, INK))
        parts.append(arrow(x, mid - 44, x, mid - 12, ACCENT, THIN, head=6))
        bx = x + 18
        parts.append(line(x + 10, mid, bx, mid, LINE_STRONG, THIN))
        parts.append(rect(bx, mid - 12, box, 24, fill=GOLD, stroke=GOLD, radius=5, fill_opacity=0.18))
        parts.append(label(bx + box / 2, mid, "·H", SMALL, GOLD))
        previous = bx + box
        parts.append(label(previous + 12, mid + 22, f"Y_{sub}", SMALL, MUTED))
    parts.append(arrow(previous, mid, 292, mid, LINE_STRONG, THIN, head=6))
    return svg("ghash-horner-figure", mid + 46, parts,
               "Horner's rule for GHASH: starting from zero, each block X_i is added and the sum is multiplied by the "
               "hash key H, giving Y_1, Y_2, up to Y_m")


# ---------------------------------------------------------------- binary fields

def binary_trinomial():
    """Reduction of a product of 2n - 1 bits modulo y^n + y^k + 1: the high part H y^n becomes H y^k + H."""
    n, k = 9, 4
    # check on a random-looking product: folding twice leaves the residue of the polynomial division
    modulus = (1 << n) | (1 << k) | 1
    product = 0b10110011101101011
    assert product.bit_length() <= 2 * n - 1
    folded = product
    while folded.bit_length() > n:
        high = folded >> n
        folded = (folded & ((1 << n) - 1)) ^ high ^ (high << k)
    remainder = product
    while remainder.bit_length() > n:
        remainder ^= modulus << (remainder.bit_length() - n - 1)
    assert folded == remainder
    cell, right = 14.5, 286
    x_of = lambda i: right - (i + 1) * cell  # bit 0 on the right
    parts = []
    y0 = 30
    for i in range(2 * n - 1):
        high = i >= n
        parts.append(rect(x_of(i) + 1, y0, cell - 2, 18, fill=GOLD if high else ACCENT, stroke=None, radius=2.5,
                          fill_opacity=0.6 if high else 0.45))
    parts.append(line(x_of(n - 1) - 0.5, y0 - 6, x_of(n - 1) - 0.5, y0 + 24, INK, THIN, dash="3 3"))
    # the high part is added back twice: at position 0 and at position k
    rows = [(y0 + 62, 0), (y0 + 100, k)]
    for y, shift in rows:
        for i in range(n - 1):
            parts.append(rect(x_of(i + shift) + 1, y, cell - 2, 18, fill=GOLD, stroke=None, radius=2.5,
                              fill_opacity=0.6))
        src = (x_of(n) + x_of(2 * n - 2)) / 2 + cell / 2
        dst = (x_of(shift) + x_of(n - 2 + shift)) / 2 + cell / 2
        parts.append(curved_arrow(src, y0 + 22, (src + dst) / 2 - 10, (y0 + 22 + y) / 2, dst, y - 3, GOLD, THIN,
                                  head=6))
    parts.append(label(x_of(n - 2) - 6, rows[0][0] + 9, "+", SMALL, GOLD, anchor="end"))
    parts.append(label(x_of(n - 2 + k) - 6, rows[1][0] + 9, "+", SMALL, GOLD, anchor="end"))
    parts.append(label(x_of(2 * n - 2), y0 - 12, "y^n = y^k + 1", SMALL, INK, anchor="start"))
    return svg("binary-trinomial-figure", rows[1][0] + 30, parts,
               "A product of 2n - 1 bits reduced modulo a trinomial: the n - 1 high bits are added back once at the "
               "bottom and once k places higher, since y to the n equals y to the k plus 1")


# ---------------------------------------------------------------- the extension tower of pairings

def pairing_tower(highlight):
    """F_p, F_(p^2) = F_p(u), F_(p^6) = F_(p^2)(v), and F_(p^12) = F_(p^6)(w) with u^2 = beta, v^3 = xi, w^2 = v."""
    levels = [("𝔽_p", 1), ("𝔽_{p^2}", 2), ("𝔽_{p^6}", 6), ("𝔽_{p^{12}}", 12)]
    steps = [("u^2 = β", 2), ("v^3 = ξ", 3), ("w^2 = v", 2)]
    for (_, low), (_, high), (_, degree) in zip(levels, levels[1:], steps):
        assert high == low * degree
    parts, x, width, height = [], 118, 116, 34
    ys = [204, 142, 80, 18]
    for (name, size), y in zip(levels, ys):
        on = size == highlight
        parts.append(rect(x - width / 2, y, width, height, fill=ACCENT if on else PANEL_STRONG,
                          stroke=ACCENT if on else LINE_STRONG, width=STROKE if on else THIN, radius=8,
                          fill_opacity=0.22 if on else None))
        parts.append(label(x, y + height / 2, name, LABEL, INK))
    for (relation, degree), lower, upper in zip(steps, ys, ys[1:]):
        parts.append(line(x, lower, x, upper + height, LINE_STRONG, STROKE))
        mid = (lower + upper + height) / 2
        parts.append(circle(x, mid, 10, fill=PANEL, stroke=GOLD))
        parts.append(note(x, mid, str(degree), size=SMALL, color=GOLD))
        parts.append(label(x + 30, mid, relation, SMALL, GOLD, anchor="start"))
    return svg(f"pairing-tower-{highlight}-figure", 250, parts,
               "The extension tower of pairings: the prime field, its quadratic extension by u with u squared equal "
               "to beta, the cubic extension by v with v cubed equal to xi, and the quadratic extension by w with w "
               "squared equal to v")


# ---------------------------------------------------------------- the rings of ML-KEM and ML-DSA

def ntt_tree(kind):
    """The splitting of X^256 + 1 by the number-theoretic transform, down to quadratics or to linear factors."""
    q, zeta, depth, leaves, half = ((3329, 17, 7, "128 · (X^2 − γ_i)", 64) if kind == "kem"
                                     else (8380417, 1753, 8, "256 · (X − r_i)", 128))
    # zeta^half is a square root of -1, so X^256 + 1 = (X^128 - zeta^half)(X^128 + zeta^half)
    assert pow(zeta, 2 * half, q) == q - 1
    # each level halves the degree: 256 / 2^depth is 2 for ML-KEM and 1 for ML-DSA
    assert 256 >> depth == (2 if kind == "kem" else 1)
    parts = []
    root = (150, 22)
    level1 = [(82, 74), (218, 74)]
    parts.append(label(*root, "X^{256} + 1", SMALL, INK))
    for (x, y), sign in zip(level1, "−+"):
        parts.append(line(root[0], root[1] + 10, x, y - 10, LINE_STRONG, THIN))
        parts.append(label(x, y, f"X^{{128}} {sign} ζ^{{{half}}}", SMALL, ACCENT))
    y2, y3 = 122, 160
    for i, (x, y) in enumerate(level1):
        for j in range(2):
            x2 = x - 34 + 68 * j
            parts.append(line(x, y + 10, x2, y2 - 5, LINE_STRONG, THIN))
            parts.append(circle(x2, y2, 4.5, fill=NODE, stroke=None))
            for k in range(2):
                x3 = x2 - 16 + 32 * k
                parts.append(line(x2, y2 + 4, x3, y3 - 4, LINE, THIN))
                parts.append(circle(x3, y3, 3.2, fill=MUTED, stroke=None))
    parts.append(note(150, y3 + 22, "⋮", size=18, color=MUTED))
    parts.append(rect(30, y3 + 42, 240, 26, fill=GOLD, stroke=GOLD, radius=6, fill_opacity=0.16))
    parts.append(label(150, y3 + 55, leaves, SMALL, GOLD))
    return svg(f"ntt-tree-{kind}-figure", y3 + 80, parts,
               "The number-theoretic transform splits X to the 256 plus 1 into two factors of degree 128, then four of "
               "degree 64, and so on down to "
               + ("128 quadratic factors" if kind == "kem" else "256 linear factors"))


# ---------------------------------------------------------------- the rings of NTRU

def ntru_convolution():
    """The pairs (a_i, b_(k - i mod n)) that contribute to c_k, drawn for n = 7 and k = 0."""
    n, k = 7, 0
    pairs = [(i, (k - i) % n) for i in range(n)]
    assert sorted(j for _, j in pairs) == list(range(n))
    cx, cy, inner, outer = 150, 118, 50, 94
    parts = [circle(cx, cy, inner, fill="none", stroke=LINE, width=GUIDE, dash="3 4"),
             circle(cx, cy, outer, fill="none", stroke=LINE, width=GUIDE, dash="3 4")]
    for i, j in pairs:
        angle = -90 + 360 * i / n
        (ax, ay), (bx, by) = polar(cx, cy, inner, angle), polar(cx, cy, outer, angle)
        parts.append(line(ax, ay, bx, by, GOLD, THIN, opacity=0.8))
        parts.append(node(ax, ay, f"a_{i}", r=12, size=12, stroke=ACCENT))
        parts.append(node(bx, by, f"b_{j}", r=12, size=12, stroke=GOLD))
    # turning the outer ring by one step gives the pairs of the next coefficient
    start, end = polar(cx, cy, outer + 22, -60), polar(cx, cy, outer + 22, -20)
    parts.append(curved_arrow(*start, *polar(cx, cy, outer + 30, -40), *end, ACCENT, THIN, head=6))
    parts.append(label(cx, cy, "c_0", LABEL, INK))
    return svg("ntru-convolution-figure", 240, parts,
               "Cyclic convolution of length 7: the coefficient c0 adds the products of a_i with b_(-i mod 7), "
               "which face each other on two rings, and turning the outer ring gives the next coefficient")


# ---------------------------------------------------------------- the algebras of linearized polynomials

def linearized_cycle():
    """Composition with z^q sends z^(q^i) to z^(q^(i+1)), and z^(q^m) = z modulo z^(q^m) - z, drawn for m = 4."""
    m = 4
    # the exponents q^i modulo q^m - 1 cycle with period m, here for q = 2
    q = 2
    assert [pow(q, i + m, q ** m - 1) for i in range(m)] == [pow(q, i, q ** m - 1) for i in range(m)]
    cx, cy, r = 150, 118, 70
    names = ["z", "z^q", "z^{q^2}", "z^{q^3}"]
    points = [polar(cx, cy, r, -90 + 90 * i) for i in range(m)]
    parts = []
    for i in range(m):
        (x1, y1), (x2, y2) = points[i], points[(i + 1) % m]
        mid = polar(cx, cy, r * 1.32, -45 + 90 * i)
        color = GOLD if i == m - 1 else ACCENT
        parts.append(curved_arrow(x1, y1, *mid, x2, y2, color, STROKE, head=7, start_gap=20, end_gap=20))
    for (x, y), name in zip(points, names):
        parts.append(node(x, y, name, r=19, size=14))
    parts.append(label(cx, cy, "∘ z^q", LABEL, ACCENT))
    parts.append(label(*polar(cx, cy, r * 1.36 + 20, -135), "z^{q^4} = z", SMALL, GOLD))
    return svg("linearized-cycle-figure", 230, parts,
               "Composition with z to the q moves z to z to the q, then to z to the q squared and q cubed, and back "
               "to z, since z to the q to the fourth equals z")


FIGURES = [
    Figure("aes-xtime", aes_xtime, "Multiplying a byte by $y$ shifts it and folds $y^8$ back."),
    Figure("aes-mixcolumns", aes_mixcolumns, "The circulant MixColumns matrix acting on one column."),
    Figure("ghash-horner", ghash_horner, "GHASH evaluates a polynomial at $H$ by Horner's rule."),
    Figure("binary-trinomial", binary_trinomial, "Reducing modulo $y^n + y^k + 1$ adds the high bits twice."),
    Figure("pairing-tower-2", lambda: pairing_tower(2), "The extension tower of pairings, with $\\mathbb{F}_{p^2}$ marked."),
    Figure("pairing-tower-6", lambda: pairing_tower(6), "The extension tower of pairings, with $\\mathbb{F}_{p^6}$ marked."),
    Figure("pairing-tower-12", lambda: pairing_tower(12),
           "The extension tower of pairings, with $\\mathbb{F}_{p^{12}}$ marked."),
    Figure("ntt-tree-kem", lambda: ntt_tree("kem"), "The ML-KEM transform splits $X^{256} + 1$ into quadratics."),
    Figure("ntt-tree-dsa", lambda: ntt_tree("dsa"), "The ML-DSA transform splits $X^{256} + 1$ into linear factors."),
    Figure("ntru-convolution", ntru_convolution, "Cyclic convolution pairs $a_i$ with $b_{k-i}$ around a circle."),
    Figure("linearized-cycle", linearized_cycle, "Composing with $z^q$ cycles the monomials $z^{q^i}$."),
]
OBJECTS = {}
