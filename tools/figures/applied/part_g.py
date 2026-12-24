"""Figures of part g of the algebras added for applications: quaternion matrices and the Jordan algebras of conic
optimization. Draw with the primitives of ..draw, as the other figure modules do, and list each figure here with a
short caption."""

import math

from ..registry import Figure
from ..draw import (ACCENT, GOLD, GREEN, INK, LABEL, LINE, LINE_STRONG, MUTED, NODE, SMALL, STROKE, THIN, GUIDE,
                    circle, label, line, path, rect, svg)


# ---------------------------------------------------------------- quaternion matrices

# the component X_s of each block of the left multiplication matrix, with its sign
_BLOCKS = [[(0, 1), (1, -1), (2, -1), (3, -1)],
           [(1, 1), (0, 1), (3, -1), (2, 1)],
           [(2, 1), (3, 1), (0, 1), (1, -1)],
           [(3, 1), (2, -1), (1, 1), (0, 1)]]
_COMPONENT_COLORS = (GOLD, ACCENT, GREEN, NODE)


def quaternion_real_blocks():
    """The block matrix of left multiplication by X = X_0 + X_1 i + X_2 j + X_3 k on quaternion vectors."""
    cell, x0, y0 = 44, 96, 16
    n = 4
    parts = []
    for r in range(n):
        for c in range(n):
            s, sign = _BLOCKS[r][c]
            color = _COMPONENT_COLORS[s]
            x, y = x0 + c * cell, y0 + r * cell
            parts.append(rect(x + 2, y + 2, cell - 4, cell - 4, fill=color, stroke=color, width=THIN, radius=4,
                              fill_opacity=0.16))
            text = ("-" if sign < 0 else "") + f"X_{s}"
            parts.append(label(x + cell / 2, y + cell / 2, text.replace("-", "−"), SMALL, INK))
    h = n * cell
    for x, d in ((x0 - 5, 6), (x0 + n * cell + 5, -6)):
        parts.append(path(f"M{x + d},{y0 - 2} L{x},{y0 - 2} L{x},{y0 + h + 2} L{x + d},{y0 + h + 2}", INK, THIN))
    parts.append(label(x0 - 44, y0 + h / 2, "L(X) =", LABEL, INK))
    # the key: the color of each component and the unit it multiplies
    ky = y0 + h + 26
    for s, unit in enumerate(("1", "i", "j", "k")):
        kx = 52 + s * 58
        parts.append(rect(kx, ky - 7, 14, 14, fill=_COMPONENT_COLORS[s], stroke=_COMPONENT_COLORS[s], width=THIN,
                          radius=3, fill_opacity=0.16))
        parts.append(label(kx + 30, ky, f"X_{s}{unit}" if s else "X_0", SMALL, MUTED))
    return svg("quaternion-real-blocks-figure", ky + 16, parts,
               "The real block matrix of left multiplication by a quaternion matrix X, whose blocks are its four "
               "component matrices with signs from the Hamilton product")


def quaternion_conjugate_transpose():
    """An entry moves across the diagonal and is conjugated, as in (X*)_pq = conj(x_qp)."""
    cell, x0, y0, n = 37, 76, 20, 4
    a, b = (0, 2), (2, 0)
    parts = []
    for i in range(n):
        for j in range(n):
            if (i, j) in (a, b):
                color, opacity = ACCENT, 0.7
            else:
                color, opacity = (GOLD, 0.35) if i == j else (ACCENT, 0.12)
            parts.append(rect(x0 + j * cell + 1.5, y0 + i * cell + 1.5, cell - 3, cell - 3, fill=color, stroke=None,
                              radius=3, fill_opacity=opacity))
    parts += [label(x0 + (a[1] + 0.5) * cell, y0 + (a[0] + 0.5) * cell, "x_{13}", SMALL, INK),
              label(x0 + (b[1] + 0.5) * cell, y0 + (b[0] + 0.5) * cell, "\\bar{x}_{13}", SMALL, INK)]
    h = n * cell
    for x, d in ((x0 - 4, 5), (x0 + n * cell + 4, -5)):
        parts.append(path(f"M{x + d},{y0 - 3} L{x},{y0 - 3} L{x},{y0 + h + 3} L{x + d},{y0 + h + 3}", INK, THIN))
    parts.append(line(x0 - 6, y0 - 6, x0 + n * cell + 6, y0 + n * cell + 6, GOLD, THIN, dash="4 4"))
    return svg("quaternion-conjugate-transpose-figure", y0 + h + 22, parts,
               "An entry of a quaternion matrix and its conjugate on the other side of the diagonal")


# ---------------------------------------------------------------- the spin factor

def spin_factor_cone():
    """The second-order cone x_0 >= |xbar| in a plane through its axis, with the branch det(x) = 1 inside it."""
    ox, oy, scale = 150, 196, 58
    reach = 2.35

    def point(t, x0):
        return ox + t * scale, oy - x0 * scale

    parts = [path(f"M{ox - reach * scale},{oy - reach * scale} L{ox},{oy} L{ox + reach * scale},"
                  f"{oy - reach * scale} Z", None, fill=ACCENT, fill_opacity=0.1)]
    parts += [line(ox, oy, *point(-reach, reach), ACCENT, STROKE), line(ox, oy, *point(reach, reach), ACCENT, STROKE)]
    # the branch x_0 = sqrt(1 + t^2) of the hyperbola det(x) = 1, asymptotic to the boundary of the cone
    steps = [-2.05 + 4.1 * k / 60 for k in range(61)]
    points = [point(t, math.sqrt(1 + t * t)) for t in steps]
    parts.append(path("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points), GOLD, STROKE))
    parts += [line(ox, oy + 6, ox, oy - reach * scale - 22, LINE_STRONG, GUIDE, dash="2 4"),
              line(ox - reach * scale - 6, oy, ox + reach * scale + 6, oy, LINE, GUIDE),
              label(ox + 12, oy - reach * scale - 18, "x_0", SMALL, MUTED),
              label(ox + reach * scale + 2, oy + 12, "\\bar{x}", SMALL, MUTED),
              circle(*point(0, 1), 3.5, fill=GOLD, stroke=None), label(ox + 12, oy - scale + 12, "e", LABEL, GOLD),
              label(*point(-1.55, 2.45), "\\rm{det} = 1", SMALL, GOLD),
              label(*point(1.98, 1.42), "\\rm{det} = 0", SMALL, ACCENT)]
    return svg("spin-factor-cone-figure", oy + 18, parts,
               "The second-order cone in a plane through its axis, with the branch of the hyperbola det(x) = 1 "
               "through the identity e inside it")


# ---------------------------------------------------------------- quaternion Hermitian matrices

def quaternion_hermitian_matrix():
    """A 3 by 3 quaternion Hermitian matrix: one real coordinate on each diagonal entry, four above the diagonal,
    and their conjugates below it, which add no coordinates."""
    cell, x0, y0, n = 50, 75, 12, 3
    mini, gap = 14, 4
    inset = (cell - 2 * mini - gap) / 2
    # the diagonal, drawn first so that the entries lie over it
    parts = [line(x0 - 6, y0 - 6, x0 + n * cell + 6, y0 + n * cell + 6, GOLD, THIN, dash="4 4")]
    for p in range(n):
        for q in range(n):
            x, y = x0 + q * cell, y0 + p * cell
            parts.append(rect(x + 2, y + 2, cell - 4, cell - 4, fill=LINE, stroke=None, radius=4, fill_opacity=0.35))
            if p == q:
                # a real diagonal entry
                size = 2 * mini + gap - 8
                parts.append(rect(x + (cell - size) / 2, y + (cell - size) / 2, size, size, fill=GOLD, stroke=GOLD,
                                  width=THIN, radius=3, fill_opacity=0.45))
                continue
            for s in range(4):
                mx = x + inset + (s % 2) * (mini + gap)
                my = y + inset + (s // 2) * (mini + gap)
                color = _COMPONENT_COLORS[s]
                if p < q:
                    parts.append(rect(mx, my, mini, mini, fill=color, stroke=color, width=THIN, radius=2,
                                      fill_opacity=0.5))
                else:
                    # the conjugate entry, fixed by the entry above the diagonal
                    parts.append(rect(mx, my, mini, mini, fill=color, stroke=color, width=THIN, radius=2,
                                      fill_opacity=0.08, dash="2 2"))
    h = n * cell
    for x, d in ((x0 - 4, 5), (x0 + n * cell + 4, -5)):
        parts.append(path(f"M{x + d},{y0 - 3} L{x},{y0 - 3} L{x},{y0 + h + 3} L{x + d},{y0 + h + 3}", INK, THIN))
    # the key: the color of each quaternion unit
    ky = y0 + h + 26
    for s, unit in enumerate(("1", "i", "j", "k")):
        kx = 86 + s * 40
        color = _COMPONENT_COLORS[s]
        parts.append(rect(kx, ky - 7, 14, 14, fill=color, stroke=color, width=THIN, radius=2, fill_opacity=0.5))
        parts.append(label(kx + 24, ky, unit, SMALL, MUTED))
    return svg("quaternion-hermitian-matrix-figure", ky + 16, parts,
               "A 3 by 3 quaternion Hermitian matrix: a real coordinate on each diagonal entry, the four "
               "coordinates of a quaternion above the diagonal, and their conjugates below it")


FIGURES = [
    Figure("quaternion-real-blocks", quaternion_real_blocks, "A quaternion matrix as a real block matrix."),
    Figure("quaternion-conjugate-transpose", quaternion_conjugate_transpose,
           "Entries cross the diagonal and are conjugated."),
    Figure("spin-factor-cone", spin_factor_cone, "The second-order cone and the level set $\\det(x) = 1$."),
    Figure("quaternion-hermitian-matrix", quaternion_hermitian_matrix,
           "Real diagonal entries, with conjugate quaternions mirrored across them."),
]
OBJECTS = {"matrix-algebras-over-quaternions": "quaternion-real-blocks",
           "jordan-algebras-quaternion-hermitian-matrices": "quaternion-hermitian-matrix"}
