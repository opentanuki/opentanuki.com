"""Figures of part f of the algebras added for applications: polynomials, computer algebra, and tensors. Each figure
is drawn with the primitives of ..draw from a small example computed from the definition in the catalogue record:
the companion matrix of a quotient R[x]/(f), the nested form of Horner's rule, the slices of the big
Coppersmith-Winograd tensor, and the layered graph of iterated matrix multiplication."""

from itertools import product

from ..registry import Figure
from ..draw import (ACCENT, GOLD, INK, LABEL, LINE_STRONG, MUTED, PANEL, SMALL, STROKE, THIN, GUIDE, arrow, circle,
                    label, line, rect, svg)


# ---------------------------------------------------------------- univariate polynomial quotients

def companion_matrix(n=4):
    """Multiplication by x on the basis 1, x, ..., x^(n-1) of R[x]/(f): column j holds x^(j+1) reduced modulo f."""
    # x * x^j is the next basis element for j < n - 1, and x^n = -(f_0 + f_1 x + ... + f_(n-1) x^(n-1))
    entries = {}
    for j in range(n):
        if j < n - 1:
            entries[(j + 1, j)] = ("1", ACCENT)
        else:
            for i in range(n):
                entries[(i, j)] = (f"−f_{i}", GOLD)
    assert len(entries) == 2 * n - 1
    cell, x0, y0 = 46, 74, 36
    names = ["1", "x"] + [f"x^{k}" for k in range(2, n + 1)]
    parts = []
    for i, j in product(range(n), repeat=2):
        x, y = x0 + j * cell, y0 + i * cell
        if (i, j) in entries:
            text, color = entries[(i, j)]
            parts.append(rect(x + 2, y + 2, cell - 4, cell - 4, fill=color, stroke=None, radius=4, fill_opacity=0.28))
            parts.append(label(x + cell / 2, y + cell / 2, text, SMALL, INK))
        else:
            parts.append(rect(x + 5, y + 5, cell - 10, cell - 10, fill="none", stroke=LINE_STRONG, width=GUIDE,
                              radius=3, dash="2 3"))
    # the rows are the coefficients of the basis elements, and column j is the image of x^j
    for i in range(n):
        parts.append(label(x0 - 18, y0 + (i + 0.5) * cell, names[i], SMALL, MUTED))
    for j in range(n):
        parts.append(label(x0 + (j + 0.5) * cell, y0 - 16, names[j + 1], SMALL, GOLD if j == n - 1 else MUTED))
    return svg("companion-matrix-figure", y0 + n * cell + 14, parts,
               f"The {n} by {n} companion matrix of f: ones below the diagonal and minus the coefficients of f "
               "in the last column")


# ---------------------------------------------------------------- polynomial evaluation

def horner_nesting(n=3):
    """The nested form a_0 + x(a_1 + x(a_2 + x a_3)) as boxes inside boxes, evaluated from the innermost outwards."""
    step, top, height, right = 68, 24, 136, 290
    parts = []
    for k in range(n + 1):
        x, y = 10 + step * k, top + 18 * k
        w, h = right - 6 * k - x, height - 36 * k
        parts.append(rect(x, y, w, h, fill=ACCENT if k < n else GOLD, stroke=ACCENT if k < n else GOLD, width=THIN,
                          radius=8, fill_opacity=0.08 + 0.07 * k))
        middle = y + h / 2
        assert abs(middle - (top + height / 2)) < 1e-9
        text = f"a_{k} + x ·" if k < n else f"a_{k}"
        parts.append(label(x + 8 if k < n else x + w / 2, middle, text, LABEL, INK, anchor="start" if k < n else "middle"))
    # the order of evaluation runs from the innermost coefficient outwards
    y = top + height + 18
    parts.append(arrow(right - 6 * n - 30, y, 22, y, GOLD, STROKE, head=8))
    return svg("horner-figure", y + 12, parts,
               "Horner's rule for a cubic polynomial as nested boxes, with an arrow from the innermost coefficient outwards")


# ---------------------------------------------------------------- the big Coppersmith-Winograd tensor

def big_cw_support(q):
    """The support of T_CW,q: triples (i, j, k) with a_i b_j c_k in the tensor."""
    support = set()
    for i in range(1, q + 1):
        support |= {(0, i, i), (i, 0, i), (i, i, 0)}
    support |= {(0, 0, q + 1), (0, q + 1, 0), (q + 1, 0, 0)}
    assert len(support) == 3 * q + 3
    return support


def big_cw_tensor(q=2):
    """The support of the big Coppersmith-Winograd tensor in the slices c_0, ..., c_(q+1) of the output index."""
    support = big_cw_support(q)
    little = {t for t in support if q + 1 not in t}
    n, cell, gap, x_start, y0 = q + 2, 15, 13, 20, 40
    parts = []
    for k in range(n):
        x0 = x_start + k * (n * cell + gap)
        for i, j in product(range(n), repeat=2):
            x, y = x0 + j * cell, y0 + i * cell
            if (i, j, k) in support:
                color = ACCENT if (i, j, k) in little else GOLD
                parts.append(rect(x + 1.2, y + 1.2, cell - 2.4, cell - 2.4, fill=color, stroke=None, radius=2.5,
                                  fill_opacity=0.9))
            else:
                parts.append(rect(x + 3, y + 3, cell - 6, cell - 6, fill="none", stroke=LINE_STRONG, width=GUIDE,
                                  radius=1.5, dash="2 2"))
        parts.append(label(x0 + n * cell / 2, y0 + n * cell + 16, f"c_{k}", SMALL, MUTED))
    parts.append(label(x_start - 10, y0 + n * cell / 2, "i", SMALL, MUTED))
    parts.append(label(x_start + n * cell / 2, y0 - 14, "j", SMALL, MUTED))
    return svg("big-cw-tensor-figure", y0 + n * cell + 32, parts,
               f"The support of the big Coppersmith-Winograd tensor for q = {q}, in {n} slices, "
               "with the entries outside the little tensor highlighted")


# ---------------------------------------------------------------- iterated matrix multiplication

def imm_layers(n=3, d=4):
    """The layered graph of IMM_{n,d}: edges from layer s - 1 to layer s carry the entries of X_s."""
    xs = [26 + (300 - 52) * s / d for s in range(d + 1)]
    ys = [52 + 50 * k for k in range(n)]
    middle = ys[n // 2]

    def layer(s):
        return [middle] if s in (0, d) else ys

    # one path 1, k_1, ..., k_(d-1), 1, highlighted
    chosen = [0, 2, 0, 1, 0]
    parts = []
    for s in range(1, d + 1):
        for a, ya in enumerate(layer(s - 1)):
            for b, yb in enumerate(layer(s)):
                on = (len(layer(s - 1)) == 1 or a == chosen[s - 1]) and (len(layer(s)) == 1 or b == chosen[s])
                parts.append(line(xs[s - 1], ya, xs[s], yb, GOLD if on else LINE_STRONG, STROKE if on else GUIDE))
        parts.append(label((xs[s - 1] + xs[s]) / 2, ys[-1] + 34, f"X_{s}", SMALL, MUTED))
    for s in range(d + 1):
        for k, y in enumerate(layer(s)):
            on = len(layer(s)) == 1 or k == chosen[s]
            parts.append(circle(xs[s], y, 6.5 if on else 5, fill=GOLD if on else PANEL, stroke=GOLD if on else ACCENT,
                                width=THIN))
    paths = n ** (d - 1)
    assert paths == 27
    return svg("imm-layers-figure", ys[-1] + 50, parts,
               f"A layered graph with {d + 1} layers whose {paths} paths from left to right are the terms of "
               f"IMM with n = {n} and d = {d}, one path highlighted")


FIGURES = [
    Figure("companion-matrix", companion_matrix, "Multiplication by $x$ in $R[x]/(f)$, the companion matrix of $f$."),
    Figure("horner-nesting", horner_nesting, "Horner's rule evaluates the nested form from the inside out."),
    Figure("big-cw-tensor", big_cw_tensor, "The big Coppersmith-Winograd tensor for $q = 2$, slice by slice."),
    Figure("imm-layers", imm_layers, "Paths through the layers give the terms of one entry of $X_1X_2X_3X_4$."),
]
OBJECTS = {"univariate-polynomial-quotients": "companion-matrix"}
