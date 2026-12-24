"""Figures of part c of the algebras added for applications: geometric algebra and physics. Draw with the
primitives of ..draw, as the other figure modules do, and list each figure here with a short caption."""

import math

from ..registry import Figure
from ..draw import (ACCENT, BG, GOLD, GREEN, INK, LINE, LINE_STRONG, MUTED, NODE, PANEL, GUIDE, SMALL, STROKE,
                    THIN, arrow, arrowhead, circle, label, line, path, rect, svg)


def _poly(points, color=LINE_STRONG, width=THIN, fill="none", fill_opacity=None, dash=None):
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points) + " Z"
    return path(d, color, width, fill=fill, fill_opacity=fill_opacity, dash=dash, join="round")


def _arc(cx, cy, r, a1, a2):
    """A circular arc from angle a1 to angle a2 in degrees, counterclockwise on the page when a2 < a1."""
    x1, y1 = cx + r * math.cos(math.radians(a1)), cy + r * math.sin(math.radians(a1))
    x2, y2 = cx + r * math.cos(math.radians(a2)), cy + r * math.sin(math.radians(a2))
    large = 1 if abs(a2 - a1) > 180 else 0
    sweep = 1 if a2 > a1 else 0
    return f"M{x1:.1f},{y1:.1f} A{r:.1f},{r:.1f} 0 {large} {sweep} {x2:.1f},{y2:.1f}"


# ---------------------------------------------------------------- degenerate Clifford algebras

def degenerate_signature():
    """The diagonal of the quadratic form as a row: r zeros, p ones, and q minus ones, braced by their counts."""
    entries = ["0", "0", "1", "1", "1", "−1", "−1"]
    colors = [GOLD, GOLD, ACCENT, ACCENT, ACCENT, GREEN, GREEN]
    n, cell, y0 = len(entries), 36, 48
    x0 = (300 - n * cell) / 2
    parts = []
    for k, (text, color) in enumerate(zip(entries, colors)):
        x = x0 + k * cell
        parts.append(label(x + cell / 2, y0 - 16, f"e_{k + 1}", SMALL, MUTED))
        parts.append(rect(x + 3, y0 + 3, cell - 6, cell - 6, fill=color, stroke=color, width=THIN, radius=5,
                          fill_opacity=0.18))
        parts.append(label(x + cell / 2, y0 + cell / 2, text, 16, INK))
    # braces under the three groups, labelled by their sizes r, p, and q
    for start, count, name, color in ((0, 2, "r", GOLD), (2, 3, "p", ACCENT), (5, 2, "q", GREEN)):
        x1, x2 = x0 + start * cell + 5, x0 + (start + count) * cell - 5
        y = y0 + cell + 8
        mid = (x1 + x2) / 2
        parts.append(path(f"M{x1:.1f},{y:.1f} Q{x1:.1f},{y + 8:.1f} {mid - 6:.1f},{y + 8:.1f} L{mid:.1f},{y + 13:.1f} "
                          f"L{mid + 6:.1f},{y + 8:.1f} Q{x2:.1f},{y + 8:.1f} {x2:.1f},{y:.1f}", color, THIN))
        parts.append(label(mid, y + 27, name, 17, color))
    return svg("degenerate-signature-figure", y0 + cell + 48, parts,
               "The squares of the generators e_1 to e_7 in an example with r = 2 squares 0, p = 3 squares 1, "
               "and q = 2 squares minus 1")


# ---------------------------------------------------------------- even Clifford algebras

def two_reflections():
    """A vector reflected in the line a and then in the line b turns by twice the angle from a to b."""
    cx, cy, R = 112, 120, 120
    angle_a, angle_b, angle_v = 0, 40, -55   # degrees above the horizontal
    parts = []

    def point(deg, r=R):
        return cx + r * math.cos(math.radians(deg)), cy - r * math.sin(math.radians(deg))

    def arc(r, d1, d2):
        """The counterclockwise arc from d1 to d2 degrees, with an arrowhead at d2."""
        (x1, y1), (x2, y2) = point(d1, r), point(d2, r)
        a = math.radians(d2)
        return (path(f"M{x1:.1f},{y1:.1f} A{r},{r} 0 0 0 {x2:.1f},{y2:.1f}", GOLD, THIN)
                + arrowhead(x2, y2, math.atan2(-math.cos(a), -math.sin(a)), GOLD, 7))

    for deg, name in ((angle_a, "a"), (angle_b, "b")):
        (x1, y1), (x2, y2) = point(deg + 180, 50), point(deg, R + 14)
        parts.append(line(x1, y1, x2, y2, LINE_STRONG, THIN, dash="4 4"))
        lx, ly = point(deg, R + 26)
        parts.append(label(lx, ly, name, SMALL + 1, MUTED))
    v1 = 2 * angle_a - angle_v           # the reflection of v in a
    v2 = 2 * angle_b - v1                # then in b
    parts.append(arc(58, angle_v, v2))
    mx, my = point((angle_v + v2) / 2 - 8, 72)
    parts.append(label(mx, my, "2θ", SMALL, GOLD))
    parts.append(path(f"M{point(angle_a, 32)[0]:.1f},{point(angle_a, 32)[1]:.1f} A32,32 0 0 0 "
                      f"{point(angle_b, 32)[0]:.1f},{point(angle_b, 32)[1]:.1f}", MUTED, THIN))
    tx, ty = point((angle_a + angle_b) / 2, 42)
    parts.append(label(tx, ty, "θ", SMALL - 1, MUTED))
    # the intermediate reflection, faint and unlabelled
    x, y = point(v1, 96)
    parts.append(arrow(cx, cy, x, y, LINE_STRONG, THIN, head=7, dash="3 3"))
    for deg, color, name in ((angle_v, ACCENT, "v"), (v2, GOLD, "v″")):
        x, y = point(deg, 104)
        parts.append(arrow(cx, cy, x, y, color, STROKE, head=8))
        lx, ly = point(deg, 122)
        parts.append(label(lx, ly, name, SMALL + 2, color))
    parts.append(circle(cx, cy, 3, fill=INK, stroke=None))
    return svg("two-reflections-figure", 232, parts,
               "Reflections of a vector v in two lines a and b at angle theta give the vector v double prime, "
               "turned by twice theta")


# ---------------------------------------------------------------- the Pauli algebra

def _axo(x, y, z, ox=112, oy=150, s=78):
    """An axonometric projection: x to the lower left, y to the right, z up."""
    return ox - 0.62 * s * x + s * y, oy + 0.36 * s * x - s * z


def pauli_grades():
    """The three generators as arrows, the bivector e_12 as an oriented square, and e_123 as an oriented cube."""
    o = _axo(0, 0, 0)
    parts = []
    # the unit cube spanned by the generators, faint, standing for the pseudoscalar
    corners = {(a, b, c): _axo(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)}
    for (a, b, c), (x, y) in corners.items():
        for d in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
            nb = (a + d[0], b + d[1], c + d[2])
            if nb in corners:
                hidden = (a, b, c) == (0, 0, 0) or nb == (0, 0, 0)
                parts.append(line(x, y, *corners[nb], LINE, GUIDE, dash="2 3" if hidden else None))
    # the bivector e_12 as the shaded square in the plane of e_1 and e_2
    square = [corners[(0, 0, 0)], corners[(1, 0, 0)], corners[(1, 1, 0)], corners[(0, 1, 0)]]
    parts.append(_poly(square, GOLD, THIN, fill=GOLD, fill_opacity=0.18))
    sx = sum(p[0] for p in square) / 4
    sy = sum(p[1] for p in square) / 4
    parts.append(label(sx + 4, sy + 1, "e_{12}", SMALL, GOLD))
    for (vec, name, dx, dy) in (((1.25, 0, 0), "e_1", -12, 8), ((0, 1.35, 0), "e_2", 8, 12), ((0, 0, 1.3), "e_3", 14, 0)):
        x, y = _axo(*vec)
        parts.append(arrow(*o, x, y, ACCENT, STROKE, head=8))
        parts.append(label(x + dx, y + dy, name, SMALL + 1, ACCENT))
    tx, ty = corners[(1, 1, 1)]
    parts.append(label(tx + 22, ty - 6, "e_{123}", SMALL, GREEN))
    parts.append(line(tx + 2, ty + 2, tx + 12, ty - 2, GREEN, THIN))
    return svg("pauli-grades-figure", 205, parts,
               "The generators e_1, e_2, e_3 as arrows, the bivector e_12 as an oriented square, and the "
               "pseudoscalar e_123 as the unit cube")


# ---------------------------------------------------------------- the spacetime algebra

def spacetime_frame():
    """The light cone of an event, with the timelike gamma_0 inside it and the spacelike gamma_1, gamma_2 outside."""
    cx, cy, h, rx, ry = 150, 112, 82, 82, 20
    parts = []
    for sign in (-1, 1):
        top = cy + sign * h
        parts.append(path(f"M{cx - rx},{top} A{rx},{ry} 0 0 0 {cx + rx},{top}", LINE_STRONG, THIN))
        parts.append(path(f"M{cx - rx},{top} A{rx},{ry} 0 0 1 {cx + rx},{top}", LINE_STRONG if sign < 0 else LINE,
                          THIN if sign < 0 else GUIDE, dash=None if sign < 0 else "3 3"))
        parts.append(line(cx, cy, cx - rx, top, LINE_STRONG, THIN))
        parts.append(line(cx, cy, cx + rx, top, LINE_STRONG, THIN))
    # the future cone, lightly filled
    parts.append(path(f"M{cx},{cy} L{cx - rx},{cy - h} A{rx},{ry} 0 0 0 {cx + rx},{cy - h} Z", None, fill=ACCENT,
                      fill_opacity=0.08))
    parts.append(arrow(cx, cy, cx, cy - h + 14, GOLD, 2, head=9))
    parts.append(label(cx + 16, cy - h + 22, "γ_0", SMALL + 2, GOLD))
    parts.append(arrow(cx, cy, cx + 128, cy + 8, ACCENT, STROKE, head=8))
    parts.append(label(cx + 128, cy + 24, "γ_1", SMALL + 1, ACCENT))
    parts.append(arrow(cx, cy, cx - 98, cy + 34, ACCENT, STROKE, head=8))
    parts.append(label(cx - 112, cy + 22, "γ_2", SMALL + 1, ACCENT))
    parts.append(circle(cx, cy, 3, fill=INK, stroke=None))
    return svg("spacetime-frame-figure", 2 * h + 2 * ry + 12, parts,
               "The light cone of an event, with the timelike frame vector gamma_0 inside it and the spacelike "
               "frame vectors gamma_1 and gamma_2 outside it")


# ---------------------------------------------------------------- the Dirac algebra

_SIGMA = [((0, 1, "1"), (1, 0, "1")), ((0, 1, "−i"), (1, 0, "i")), ((0, 0, "1"), (1, 1, "−1"))]


def _gamma_entries(mu):
    """The nonzero entries of the Dirac matrix gamma^mu as (row, column, value)."""
    if mu == 0:
        return [(0, 0, "1"), (1, 1, "1"), (2, 2, "−1"), (3, 3, "−1")]
    out = []
    for r, c, v in _SIGMA[mu - 1]:
        out.append((r, c + 2, v))
        out.append((r + 2, c, v[1:] if v.startswith("−") else "−" + v))
    return out


def gamma_matrices():
    """The four gamma matrices of the Dirac representation, each as a 4 by 4 grid of its nonzero entries."""
    cell, gap_x, gap_y = 24, 40, 40
    left = (300 - 2 * 4 * cell - gap_x) / 2
    colors = {"1": ACCENT, "−1": ACCENT, "i": GOLD, "−i": GOLD}
    parts = []
    for mu in range(4):
        gx = left + (mu % 2) * (4 * cell + gap_x)
        gy = 28 + (mu // 2) * (4 * cell + gap_y)
        parts.append(label(gx + 2 * cell, gy - 14, f"γ^{mu}", SMALL + 2, INK))
        parts.append(rect(gx, gy, 4 * cell, 4 * cell, fill=PANEL, stroke=LINE, radius=3))
        parts.append(line(gx + 2 * cell, gy + 3, gx + 2 * cell, gy + 4 * cell - 3, LINE, GUIDE, dash="2 3"))
        parts.append(line(gx + 3, gy + 2 * cell, gx + 4 * cell - 3, gy + 2 * cell, LINE, GUIDE, dash="2 3"))
        for r, c, v in _gamma_entries(mu):
            x, y = gx + c * cell, gy + r * cell
            color = colors[v]
            parts.append(rect(x + 2, y + 2, cell - 4, cell - 4, fill=color, stroke=None, radius=3, fill_opacity=0.22))
            parts.append(label(x + cell / 2, y + cell / 2, v, 12.5, INK))
    return svg("gamma-matrices-figure", 28 + 8 * cell + gap_y + 6, parts,
               "The gamma matrices of the Dirac representation, with entries 1 and minus 1 in blue and i and "
               "minus i in gold")


# ---------------------------------------------------------------- projective geometric algebra

def pga_planes():
    """Two planes meeting in a line, their outer product, and two points joined by the regressive product."""
    parts = []
    p1 = [(40, 150), (150, 186), (250, 120), (140, 84)]           # a horizontal plane
    p2 = [(105, 40), (190, 64), (190, 186), (105, 162)]            # a vertical plane crossing it
    parts.append(_poly(p1, ACCENT, THIN, fill=ACCENT, fill_opacity=0.12))
    parts.append(_poly(p2, GREEN, THIN, fill=GREEN, fill_opacity=0.12))
    # the line where the planes meet
    a, b = (105, 117), (190, 145)
    parts.append(line(*a, *b, GOLD, 2.2, cap="round"))
    parts.append(label(222, 158, "x ∧ y", SMALL, GOLD))
    parts.append(label(52, 166, "x", SMALL + 1, ACCENT))
    parts.append(label(118, 34, "y", SMALL + 1, GREEN))
    # two points and the line through them
    P, Q = (214, 48), (266, 82)
    ux, uy = Q[0] - P[0], Q[1] - P[1]
    parts.append(line(P[0] - 0.5 * ux, P[1] - 0.5 * uy, Q[0] + 0.5 * ux, Q[1] + 0.5 * uy, LINE_STRONG, THIN))
    for (x, y), name, dx in ((P, "P", -12), (Q, "Q", 13)):
        parts.append(circle(x, y, 4, fill=INK, stroke=None))
        parts.append(label(x + dx, y - 10, name, SMALL + 1, INK))
    parts.append(label(276, 112, "P ∨ Q", SMALL, MUTED))
    return svg("pga-planes-figure", 200, parts,
               "Two planes x and y meeting in the line x wedge y, and two points P and Q joined by the line "
               "P vee Q")


# ---------------------------------------------------------------- the motor algebra

def screw_motion():
    """A triangle carried along a helix about a vertical axis, the rigid motion of a motor."""
    cx, top, bottom, rx, ry = 150, 30, 196, 74, 17
    parts = [line(cx, bottom + 4, cx, top - 8, LINE_STRONG, THIN, dash="5 4"),
             arrowhead(cx, top - 12, -math.pi / 2, LINE_STRONG, 8)]
    turns, steps, a0 = 1.5, 180, math.pi * 0.75
    rise = bottom - top - 44

    def at(t):
        a = a0 + 2 * math.pi * turns * t
        return cx + rx * math.cos(a), bottom - 16 - rise * t + ry * math.sin(a), math.sin(a)

    pts = [at(k / steps) for k in range(steps + 1)]
    # the helix, solid in front of the axis and dashed behind it
    for k in range(steps):
        (x1, y1, s1), (x2, y2, _) = pts[k], pts[k + 1]
        front = s1 > 0
        parts.append(line(x1, y1, x2, y2, GOLD if front else LINE_STRONG, 1.8 if front else GUIDE,
                          dash=None if front else "2 3"))

    def body(t, color, opacity):
        x, y, _ = at(t)
        tri = [(x - 12, y + 7), (x + 12, y + 7), (x, y - 14)]
        return _poly(tri, color, STROKE, fill=color, fill_opacity=opacity)

    parts.append(body(0.0, ACCENT, 0.3))
    parts.append(body(0.5, MUTED, 0.12))
    parts.append(body(1.0, GOLD, 0.3))
    parts.append(label(cx + 10, top - 4, "axis", SMALL - 1, MUTED, anchor="start"))
    return svg("screw-motion-figure", 214, parts,
               "A rigid body carried along a helix about an axis, the screw motion that a motor represents")


# ---------------------------------------------------------------- conformal geometric algebra

def conformal_lift():
    """Points of a line lifted to the parabola of null vectors; a secant cuts out a pair of points, a 0-sphere."""
    ox, oy, scale = 150, 182, 34
    parts = [line(18, oy, 282, oy, LINE_STRONG, THIN), label(276, oy + 14, "x", SMALL, MUTED)]

    def lift(x):
        return ox + scale * x, oy - 22 - 11 * x * x

    curve = [lift(-3.7 + 7.4 * k / 80) for k in range(81)]
    parts.append(path("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in curve), ACCENT, 2))
    for x in (-2.6, -1.2, 0.0, 1.5):
        bx, by = ox + scale * x, oy
        lx, ly = lift(x)
        parts.append(line(bx, by, lx, ly + 5, LINE, GUIDE, dash="2 3"))
        parts.append(circle(bx, by, 3, fill=MUTED, stroke=None))
        parts.append(circle(lx, ly, 4, fill=ACCENT, stroke=None))
    # a secant through two lifted points meets the parabola in the pair of points it represents
    a, b = lift(-1.2), lift(1.5)
    dx, dy = b[0] - a[0], b[1] - a[1]
    parts.append(line(a[0] - 0.35 * dx, a[1] - 0.35 * dy, b[0] + 0.35 * dx, b[1] + 0.35 * dy, GOLD, STROKE))
    for x in (-1.2, 1.5):
        parts.append(circle(ox + scale * x, oy, 4.5, fill=BG, stroke=GOLD, width=1.6))
    parts.append(label(ox + scale * 3.3 + 14, lift(3.3)[1] + 4, "X", SMALL + 1, ACCENT))
    return svg("conformal-lift-figure", 200, parts,
               "Points of a line lifted to the parabola of null vectors, and a secant cutting out a pair of points")


FIGURES = [
    Figure("degenerate-signature", degenerate_signature, "The squares of the generators: $r$ zeros, $p$ ones, and $q$ minus ones."),
    Figure("two-reflections", two_reflections, "Two reflections compose to a rotation by twice their angle."),
    Figure("pauli-grades", pauli_grades, "Blades of grades one, two, and three in space."),
    Figure("spacetime-frame", spacetime_frame, "The light cone, with timelike $\\gamma_0$ and spacelike $\\gamma_k$."),
    Figure("gamma-matrices", gamma_matrices, "The four gamma matrices of the Dirac representation."),
    Figure("pga-planes", pga_planes, "Planes meet in a line, and two points join to a line."),
    Figure("screw-motion", screw_motion, "A motor moves a body along a screw."),
    Figure("conformal-lift", conformal_lift, "Points lift to null vectors on a paraboloid."),
]

OBJECTS = {"degenerate-clifford-algebras": "degenerate-signature", "even-clifford-algebras": "two-reflections",
           "pauli-algebra": "pauli-grades", "spacetime-algebra": "spacetime-frame", "dirac-algebra": "gamma-matrices",
           "projective-geometric-algebra": "pga-planes", "motor-algebra": "screw-motion",
           "conformal-geometric-algebra": "conformal-lift"}
