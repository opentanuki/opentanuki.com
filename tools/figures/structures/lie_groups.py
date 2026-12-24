"""Figures of the lie groups share: the Lie groups as affine algebraic groups and the infinite finitely
generated groups. A Lie group with its tangent space at the identity, the level sets that the classical groups
preserve, an invertible matrix acting on the unit square, lines through the origin permuted by a projective
transformation, a rotated frame on the sphere, the light cone, the double cover of the rotation group, the
eigenvalues of a unitary matrix, a rigid motion of a frame, the patterns of the triangular matrix groups, the
root system of G_2, a braid, the Cayley graph of a free group, the alcoves of an affine Weyl group, a change
of lattice basis by an integer matrix of determinant one, the unit square under a real matrix of determinant one,
the symplectic form as a sum of areas, the compact symplectic group as an intersection, a frame turned and scaled by
a conformal matrix, a grid under an affine map, and similar triangles."""

import math

from ..draw import (ACCENT, BG, GOLD, GREEN, INK, LABEL, LINE, LINE_STRONG, MUTED, NODE, PANEL, PANEL_STRONG,
                    NOTE, SMALL, STROKE, THIN, GUIDE, arrow, arrowhead, circle, curved_arrow, label, line, path, polar,
                    rect, svg)
from ..registry import Figure

_STRANDS = [ACCENT, GOLD, GREEN, "#c79ad6"]


def _polyline(points, color=ACCENT, width=STROKE, dash=None, close=False, fill="none", fill_opacity=None):
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points) + (" z" if close else "")
    return path(d, color, width, fill=fill, dash=dash, fill_opacity=fill_opacity, join="round")


# ---------------------------------------------------------------- Lie groups in general

def tangent_space():
    """A curved surface standing for the group, its tangent plane at the identity, and a one-parameter subgroup."""
    parts = []
    # the group: a bent sheet drawn by its outline, lightly filled
    sheet = ("M38,150 C70,96 120,84 160,96 C206,110 240,92 270,60 L276,118 "
             "C246,152 210,170 166,160 C122,150 78,166 46,206 Z")
    parts.append(path(sheet, LINE_STRONG, THIN, fill=ACCENT, fill_opacity=0.10))
    # the tangent plane at the identity e = (156, 128)
    ex, ey = 156, 128
    plane = [(ex - 92, ey + 22), (ex + 40, ey - 30), (ex + 104, ey - 6), (ex - 28, ey + 46)]
    parts.append(_polyline(plane, GOLD, THIN, close=True, fill=GOLD, fill_opacity=0.10))
    # a one-parameter subgroup through e, tangent to X
    pts = []
    for k in range(21):
        t = (k - 10) / 10
        pts.append((ex + 70 * t, ey - 26 * t + 22 * t * t))
    parts.append(_polyline(pts, ACCENT, 2))
    parts.append(arrow(ex, ey, ex + 54, ey - 20, GOLD, 2.2, head=9))
    parts.append(circle(ex, ey, 3.4, fill=INK, stroke=None))
    parts += [label(ex - 4, ey + 16, "e", LABEL, INK), label(ex + 62, ey - 30, "X", LABEL, GOLD),
              label(52, 128, "G", LABEL, ACCENT), label(ex + 92, ey + 14, "𝔤", LABEL + 2, GOLD)]
    return svg("lie-groups-tangent-figure", 220, parts,
               "A curved group G with its tangent plane at the identity e, the Lie algebra, and a curve through e "
               "tangent to a vector X")


def level_sets():
    """Three panels: the circle kept by O(2), the hyperbola kept by O(1, 1), and the area kept by SL_2."""
    parts = []
    r = 30
    centers = [(52, 92), (150, 92), (248, 92)]
    for cx, cy in centers:
        parts.append(line(cx - 44, cy, cx + 44, cy, LINE, GUIDE))
        parts.append(line(cx, cy - 44, cx, cy + 44, LINE, GUIDE))
    # the circle with a point and its rotated image
    cx, cy = centers[0]
    parts.append(circle(cx, cy, r, fill="none", stroke=ACCENT, width=1.8))
    p, q = polar(cx, cy, r, -20), polar(cx, cy, r, -80)
    parts.append(path(f"M{p[0]:.1f},{p[1]:.1f} A{r},{r} 0 0 0 {q[0]:.1f},{q[1]:.1f}", GOLD, 2.2))
    parts.append(arrowhead(q[0], q[1], math.radians(-170), GOLD, 8))
    parts += [circle(*p, 3, fill=INK, stroke=None), circle(*q, 3, fill=INK, stroke=None)]
    # the hyperbola x^2 - y^2 = a^2 with a point moved along its branch by a boost
    cx, cy = centers[1]
    a = 16
    for sign in (1, -1):
        branch = [(cx + sign * a * math.cosh(t / 10), cy - a * math.sinh(t / 10)) for t in range(-17, 18)]
        parts.append(_polyline(branch, ACCENT, 1.8))
    parts.append(line(cx - 40, cy - 40, cx + 40, cy + 40, LINE_STRONG, GUIDE, dash="2 3"))
    parts.append(line(cx - 40, cy + 40, cx + 40, cy - 40, LINE_STRONG, GUIDE, dash="2 3"))
    arc = [(cx + a * math.cosh(t / 10), cy - a * math.sinh(t / 10)) for t in range(0, 13)]
    parts.append(_polyline(arc, GOLD, 2.2))
    parts.append(arrowhead(*arc[-1], math.atan2(arc[-1][1] - arc[-2][1], arc[-1][0] - arc[-2][0]), GOLD, 8))
    parts += [circle(*arc[0], 3, fill=INK, stroke=None), circle(*arc[-1], 3, fill=INK, stroke=None)]
    # a unit square and a sheared parallelogram of the same area
    cx, cy = centers[2]
    s = 26
    square = [(cx, cy), (cx + s, cy), (cx + s, cy - s), (cx, cy - s)]
    shear = [(cx, cy), (cx + s, cy), (cx + s + 18, cy - s), (cx + 18, cy - s)]
    parts.append(_polyline(square, ACCENT, 1.4, close=True, fill=ACCENT, fill_opacity=0.16))
    parts.append(_polyline(shear, GOLD, 2, close=True, fill=GOLD, fill_opacity=0.14))
    parts += [label(52, 160, "\\rm{O}(2)", SMALL, MUTED), label(150, 160, "\\rm{O}(1, 1)", SMALL, MUTED),
              label(248, 160, "\\rm{SL}_2", SMALL, MUTED)]
    return svg("lie-groups-level-sets-figure", 176, parts,
               "A rotation moving a point along a circle, a boost moving a point along a hyperbola, and a shear "
               "that keeps the area of a square")


def square_to_parallelogram():
    """The unit square and its image under an invertible matrix A, with the images of e_1 and e_2."""
    parts = []
    o1, o2, s = (36, 150), (176, 150), 64
    parts.append(_polyline([o1, (o1[0] + s, o1[1]), (o1[0] + s, o1[1] - s), (o1[0], o1[1] - s)], LINE_STRONG, THIN,
                           close=True, fill=ACCENT, fill_opacity=0.12))
    parts += [arrow(*o1, o1[0] + s, o1[1], ACCENT, 2, head=8), arrow(*o1, o1[0], o1[1] - s, ACCENT, 2, head=8),
              label(o1[0] + s + 2, o1[1] + 14, "e_1", SMALL, ACCENT), label(o1[0] - 14, o1[1] - s + 2, "e_2", SMALL, ACCENT)]
    a1, a2 = (78, -20), (26, -70)
    far = (o2[0] + a1[0] + a2[0], o2[1] + a1[1] + a2[1])
    parts.append(_polyline([o2, (o2[0] + a1[0], o2[1] + a1[1]), far, (o2[0] + a2[0], o2[1] + a2[1])], LINE_STRONG, THIN,
                           close=True, fill=GOLD, fill_opacity=0.14))
    parts += [arrow(*o2, o2[0] + a1[0], o2[1] + a1[1], GOLD, 2, head=8),
              arrow(*o2, o2[0] + a2[0], o2[1] + a2[1], GOLD, 2, head=8),
              label(o2[0] + a1[0] + 4, o2[1] + a1[1] + 16, "Ae_1", SMALL, GOLD),
              label(o2[0] + a2[0] - 20, o2[1] + a2[1] - 2, "Ae_2", SMALL, GOLD)]
    parts.append(curved_arrow(112, 92, 140, 72, 166, 92, MUTED, THIN, head=7))
    parts.append(label(140, 64, "A", LABEL, INK))
    return svg("lie-groups-square-figure", 176, parts,
               "The unit square spanned by e_1 and e_2 and its image, the parallelogram spanned by Ae_1 and Ae_2")


def projective_lines():
    """Lines through the origin, with one line and its image under a projective transformation."""
    parts = []
    cx, cy, r = 150, 104, 84
    for deg in range(0, 180, 18):
        x1, y1 = polar(cx, cy, r, deg)
        x2, y2 = polar(cx, cy, r, deg + 180)
        parts.append(line(x1, y1, x2, y2, LINE, GUIDE))
    for deg, color in ((-18, ACCENT), (-72, GOLD)):
        x1, y1 = polar(cx, cy, r, deg)
        x2, y2 = polar(cx, cy, r, deg + 180)
        parts.append(line(x1, y1, x2, y2, color, 2))
    parts.append(curved_arrow(*polar(cx, cy, 62, -24), *polar(cx, cy, 82, -45), *polar(cx, cy, 62, -66), MUTED, THIN,
                              head=7))
    parts.append(circle(cx, cy, 3, fill=INK, stroke=None))
    parts += [label(*polar(cx, cy, r + 10, -18), "ℓ", LABEL, ACCENT),
              label(*polar(cx, cy, r + 12, -72), "Aℓ", LABEL, GOLD)]
    return svg("lie-groups-projective-figure", 208, parts,
               "Lines through the origin, with a line l and its image Al under a projective transformation")


# ---------------------------------------------------------------- rotations, the light cone, double covers

def _rot(v, ax, ay):
    x, y, z = v
    y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
    x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
    return x, y, z


def rotated_frame():
    """A sphere with an axis u, a latitude circle about it, and a vector v turned to v' along that circle."""
    cx, cy, s = 150, 112, 84
    view = (0.42, -0.5)

    def proj(v):
        x, y, z = _rot(v, *view)
        return cx + s * x, cy - s * y, z
    parts = [circle(cx, cy, s, fill=ACCENT, stroke=LINE_STRONG, width=THIN, fill_opacity=0.06)]
    # the equator for depth
    eq = [proj((math.cos(math.radians(t)), 0, math.sin(math.radians(t)))) for t in range(0, 361, 6)]
    front = [p for p in eq if p[2] >= 0]
    back = [p for p in eq if p[2] < 0]
    parts.append(_polyline([(x, y) for x, y, _ in back], LINE, GUIDE, dash="3 4"))
    parts.append(_polyline([(x, y) for x, y, _ in front], LINE_STRONG, GUIDE))
    # the axis u, tilted, through the centre
    u = (0.25, 0.92, 0.3)
    n = math.sqrt(sum(c * c for c in u))
    u = tuple(c / n for c in u)
    top, bottom = proj(tuple(1.18 * c for c in u)), proj(tuple(-1.0 * c for c in u))
    parts.append(line(bottom[0], bottom[1], cx, cy, LINE, THIN, dash="3 4"))
    parts.append(arrow(cx, cy, top[0], top[1], INK, 1.6, head=9))
    parts.append(label(top[0] + 12, top[1] + 2, "u", LABEL, INK))
    # an orthonormal pair perpendicular to u, and the latitude circle at height h
    a = (1.0, 0.0, 0.0)
    dot = sum(x * y for x, y in zip(a, u))
    a = tuple(x - dot * y for x, y in zip(a, u))
    na = math.sqrt(sum(c * c for c in a))
    a = tuple(c / na for c in a)
    b = (u[1] * a[2] - u[2] * a[1], u[2] * a[0] - u[0] * a[2], u[0] * a[1] - u[1] * a[0])
    h, rho = 0.45, math.sqrt(1 - 0.45 ** 2)

    def lat(t):
        t = math.radians(t)
        return proj(tuple(h * uu + rho * (math.cos(t) * aa + math.sin(t) * bb) for uu, aa, bb in zip(u, a, b)))
    circ = [lat(t) for t in range(0, 361, 6)]
    seg = []
    for p in circ:
        if seg and (p[2] >= 0) != (seg[-1][2] >= 0):
            parts.append(_polyline([(x, y) for x, y, _ in seg], LINE_STRONG if seg[-1][2] >= 0 else LINE,
                                   THIN if seg[-1][2] >= 0 else GUIDE, dash=None if seg[-1][2] >= 0 else "3 4"))
            seg = [seg[-1]]
        seg.append(p)
    parts.append(_polyline([(x, y) for x, y, _ in seg], LINE_STRONG if seg[-1][2] >= 0 else LINE,
                           THIN if seg[-1][2] >= 0 else GUIDE, dash=None if seg[-1][2] >= 0 else "3 4"))
    t0, t1 = 160, 250
    v, w = lat(t0), lat(t1)
    turn = [lat(t0 + k * (t1 - t0) / 30) for k in range(31)]
    parts.append(_polyline([(x, y) for x, y, _ in turn[1:-2]], GOLD, 2.2))
    (px, py, _), (qx, qy, _) = turn[-3], turn[-2]
    parts.append(arrowhead(qx, qy, math.atan2(qy - py, qx - px), GOLD, 9))
    parts += [arrow(cx, cy, v[0], v[1], ACCENT, 2, head=9), arrow(cx, cy, w[0], w[1], ACCENT, 2, head=9),
              label(v[0] - 10, v[1] - 12, "v", LABEL, ACCENT), label(w[0] + 8, w[1] + 12, "v′", LABEL, ACCENT)]
    parts.append(circle(cx, cy, 2.6, fill=INK, stroke=None))
    return svg("lie-groups-rotation-figure", 216, parts,
               "A sphere with an axis u through its centre and a vector v turned about u to v'")


def light_cone():
    """The light cone of spacetime with the time and space axes and the axes of a boosted observer."""
    cx, cy = 150, 110
    h, rx, ry = 78, 70, 16
    parts = []
    for sign in (-1, 1):
        y = cy - sign * h
        parts.append(path(f"M{cx - rx},{y} A{rx},{ry} 0 0 0 {cx + rx},{y}", LINE_STRONG, THIN, fill="none"))
        parts.append(path(f"M{cx - rx},{y} A{rx},{ry} 0 0 1 {cx + rx},{y}",
                          LINE_STRONG if sign == 1 else LINE, THIN if sign == 1 else GUIDE,
                          dash=None if sign == 1 else "3 4"))
        parts.append(path(f"M{cx - rx},{y} A{rx},{ry} 0 0 0 {cx + rx},{y} L{cx},{cy} Z", None, 0, fill=ACCENT,
                          fill_opacity=0.08))
    parts += [line(cx - rx, cy - h, cx + rx, cy + h, LINE_STRONG, THIN),
              line(cx + rx, cy - h, cx - rx, cy + h, LINE_STRONG, THIN)]
    # the observer's axes and the boosted axes, symmetric about the light ray
    parts += [arrow(cx, cy + h + 10, cx, cy - h - 18, INK, 1.4, head=8), label(cx + 12, cy - h - 16, "t", LABEL, INK),
              arrow(cx - rx - 22, cy, cx + rx + 26, cy, INK, 1.4, head=8), label(cx + rx + 28, cy + 14, "x", LABEL, INK)]
    k = 0.42
    parts += [line(cx - 60 * k, cy + 60, cx + 70 * k, cy - 70, GOLD, 2, dash="5 3"),
              line(cx - 76, cy + 76 * k, cx + 86, cy - 86 * k, GOLD, 2, dash="5 3"),
              label(cx + 70 * k + 12, cy - 70, "t′", LABEL, GOLD), label(cx + 92, cy - 86 * k - 10, "x′", LABEL, GOLD)]
    parts.append(circle(cx, cy, 2.6, fill=INK, stroke=None))
    return svg("lie-groups-light-cone-figure", 220, parts,
               "The light cone of spacetime with time axis t and space axis x, and the axes t' and x' of a boosted "
               "observer")


def double_cover(top, bottom, points, image, title, name):
    """A large circle standing for the covering group, two opposite points on it, and their common image."""
    parts = []
    cx, cy, r = 112, 66, 46
    bx, by, br = 112, 178, 22
    parts.append(circle(cx, cy, r, fill=ACCENT, stroke=ACCENT, width=1.8, fill_opacity=0.06))
    parts.append(circle(bx, by, br, fill=GOLD, stroke=GOLD, width=1.8, fill_opacity=0.06))
    p, q = polar(cx, cy, r, 200), polar(cx, cy, r, 20)
    m = polar(bx, by, br, 270)
    parts += [line(*p, *q, LINE, GUIDE, dash="2 3"),
              circle(*p, 3.4, fill=INK, stroke=None), circle(*q, 3.4, fill=INK, stroke=None),
              circle(*m, 3.4, fill=INK, stroke=None)]
    parts.append(curved_arrow(p[0] - 2, p[1] + 6, p[0] - 4, m[1] - 34, m[0] - 6, m[1] - 4, MUTED, THIN, head=7))
    parts.append(curved_arrow(q[0] + 2, q[1] + 6, q[0] + 4, m[1] - 34, m[0] + 6, m[1] - 4, MUTED, THIN, head=7))
    parts += [label(p[0] - 14, p[1] - 6, points[0], LABEL, ACCENT), label(q[0] + 18, q[1] - 8, points[1], LABEL, ACCENT),
              label(m[0] + 30, m[1] + 4, image, LABEL, GOLD, anchor="start"),
              label(cx + r + 14, cy - 34, top, SMALL, MUTED, anchor="start"),
              label(bx + br + 14, by + 8, bottom, SMALL, MUTED, anchor="start")]
    return svg(name, 214, parts, title)


def su2_cover():
    return double_cover("\\rm{SU}(2)", "\\rm{SO}(3)", ("q", "−q"), "R(q)",
                        "Two opposite unit quaternions q and -q with the same rotation R(q)", "lie-groups-su2-figure")


def spin_cover():
    return double_cover("\\rm{Spin}", "\\rm{SO}", ("x", "−x"), "v ↦ xv\\bar{x}",
                        "Two opposite elements x and -x of a spin group with the same rotation", "lie-groups-spin-figure")


def unitary_eigenvalues():
    """The unit circle in the complex plane with the eigenvalues of a unitary matrix on it."""
    cx, cy, r = 150, 108, 70
    parts = [line(cx - 96, cy, cx + 96, cy, LINE, GUIDE), line(cx, cy - 92, cx, cy + 92, LINE, GUIDE),
             circle(cx, cy, r, fill=ACCENT, stroke=ACCENT, width=1.8, fill_opacity=0.06)]
    for k, deg in enumerate((-35, -150, 110)):
        x, y = polar(cx, cy, r, deg)
        parts.append(line(cx, cy, x, y, LINE_STRONG, GUIDE, dash="2 3"))
        parts.append(circle(x, y, 4.2, fill=GOLD, stroke=None))
        lx, ly = polar(cx, cy, r + 18, deg)
        parts.append(label(lx, ly, f"λ_{k + 1}", SMALL, GOLD))
    parts += [label(cx + 90, cy - 12, "\\rm{Re}", SMALL, MUTED), label(cx + 18, cy - 90, "\\rm{Im}", SMALL, MUTED),
              label(cx + r + 8, cy + 13, "1", SMALL, MUTED)]
    return svg("lie-groups-unitary-figure", 216, parts,
               "The unit circle in the complex plane with three eigenvalues of a unitary matrix on it")


# ---------------------------------------------------------------- motions and triangular groups

def rigid_motion():
    """A coordinate frame at the origin and its image under a rotation followed by a translation t."""
    parts = []

    def frame(ox, oy, angle, color, names):
        out = []
        dirs = [(angle, 46), (angle - 90, 46), (angle + 145, 30)]
        for (deg, length), name in zip(dirs, names):
            x, y = polar(ox, oy, length, deg)
            out.append(arrow(ox, oy, x, y, color, 2, head=8))
            lx, ly = polar(ox, oy, length + 13, deg)
            out.append(label(lx, ly, name, SMALL, color))
        out.append(circle(ox, oy, 3, fill=INK, stroke=None))
        return out
    o = (70, 150)
    p = (214, 92)
    parts += frame(*o, 0, ACCENT, ["e_1", "e_2", "e_3"])
    parts += frame(*p, -28, GOLD, ["Ae_1", "Ae_2", "Ae_3"])
    parts.append(arrow(o[0] + 6, o[1] - 3, p[0] - 7, p[1] + 3, MUTED, THIN, head=8, dash="4 3"))
    parts.append(label(146, 136, "t", LABEL, INK))
    return svg("lie-groups-rigid-motion-figure", 206, parts,
               "A coordinate frame e_1, e_2, e_3 at the origin and its image Ae_1, Ae_2, Ae_3 moved by the "
               "translation t")


def triangular(kind):
    """The pattern of a 5 x 5 matrix in the Borel, unitriangular, or Heisenberg group."""
    n, cell = 5, 30
    x0, y0 = (300 - n * cell) / 2, 14
    parts = []
    for i in range(n):
        for j in range(n):
            x, y = x0 + j * cell, y0 + i * cell
            if i > j:
                parts.append(rect(x, y, cell, cell, fill=PANEL, stroke=LINE, width=1))
                parts.append(label(x + cell / 2, y + cell / 2, "0", SMALL, MUTED))
            elif i == j:
                parts.append(rect(x, y, cell, cell, fill=GOLD, stroke=LINE, width=1, fill_opacity=0.35))
                parts.append(label(x + cell / 2, y + cell / 2, "1" if kind != "borel" else "∗", SMALL, INK))
            else:
                free = kind != "heisenberg" or i == 0 or j == n - 1
                if free:
                    parts.append(rect(x, y, cell, cell, fill=ACCENT, stroke=LINE, width=1, fill_opacity=0.28))
                    parts.append(label(x + cell / 2, y + cell / 2, "∗", SMALL, INK))
                else:
                    parts.append(rect(x, y, cell, cell, fill=PANEL, stroke=LINE, width=1))
                    parts.append(label(x + cell / 2, y + cell / 2, "0", SMALL, MUTED))
    titles = {"borel": "An invertible upper triangular matrix, with units on the diagonal",
              "unitriangular": "An upper unitriangular matrix, with ones on the diagonal",
              "heisenberg": "A Heisenberg matrix, with free entries in the first row and the last column"}
    return svg(f"lie-groups-{kind}-figure", y0 * 2 + n * cell, parts, titles[kind])


# ---------------------------------------------------------------- G_2

def g2_roots():
    """The root system G_2: six short roots and six long roots, with the hexagons through their tips."""
    cx, cy, r = 150, 110, 46
    parts = []
    short = [polar(cx, cy, r, 60 * k) for k in range(6)]
    long_ = [polar(cx, cy, r * math.sqrt(3), 30 + 60 * k) for k in range(6)]
    parts.append(_polyline(long_, LINE_STRONG, GUIDE, dash="3 4", close=True))
    parts.append(_polyline(short, LINE_STRONG, GUIDE, dash="3 4", close=True))
    for x, y in long_:
        parts.append(arrow(cx, cy, x, y, GOLD, 2, head=9))
    for x, y in short:
        parts.append(arrow(cx, cy, x, y, ACCENT, 2, head=9))
    parts.append(circle(cx, cy, 3, fill=INK, stroke=None))
    a1 = polar(cx, cy, r + 14, 0)
    a2 = polar(cx, cy, r * math.sqrt(3) + 14, 150)
    parts += [label(a1[0] + 2, a1[1] + 1, "α_1", SMALL, ACCENT), label(a2[0] - 4, a2[1], "α_2", SMALL, GOLD)]
    return svg("lie-groups-g2-figure", 220, parts, "The twelve roots of G2, six short and six long")


# ---------------------------------------------------------------- infinite groups

def braid():
    """A braid on four strands, the word sigma_1 sigma_2^{-1} sigma_3 sigma_1 read from top to bottom."""
    xs = [96, 136, 176, 216]
    top, step = 24, 40
    word = [(1, 1), (2, -1), (3, 1), (1, 1)]
    strand_at = list(range(4))
    parts = []
    for x in xs:
        parts.append(circle(x, top - 8, 3, fill=MUTED, stroke=None))

    def over(x1, y1, x2, y2, color):
        d = f"M{x1:.1f},{y1:.1f} C{x1:.1f},{y1 + step / 2:.1f} {x2:.1f},{y2 - step / 2:.1f} {x2:.1f},{y2:.1f}"
        return path(d, BG, 8.5) + path(d, color, 3)
    y = top
    for k, (i, sign) in enumerate(word):
        a, b = i - 1, i
        layer = []
        for pos in range(4):
            if pos not in (a, b):
                layer.append(line(xs[pos], y, xs[pos], y + step, _STRANDS[strand_at[pos]], 3))
        # sigma_i: the strand at position i passes over the strand at i + 1; the inverse crosses the other way
        upper, lower = (a, b) if sign == 1 else (b, a)
        d_under = (f"M{xs[lower]:.1f},{y:.1f} C{xs[lower]:.1f},{y + step / 2:.1f} {xs[upper]:.1f},"
                   f"{y + step / 2:.1f} {xs[upper]:.1f},{y + step:.1f}")
        layer.append(path(d_under, _STRANDS[strand_at[lower]], 3))
        layer.append(over(xs[upper], y, xs[lower], y + step, _STRANDS[strand_at[upper]]))
        parts += layer
        name = f"σ_{i}" if sign == 1 else f"σ_{i}^{{−1}}"
        parts.append(label(44, y + step / 2, name, SMALL, MUTED))
        strand_at[a], strand_at[b] = strand_at[b], strand_at[a]
        y += step
    for x in xs:
        parts.append(circle(x, y + 8, 3, fill=MUTED, stroke=None))
    return svg("lie-groups-braid-figure", y + 24, parts,
               "A braid on four strands, the word sigma_1 sigma_2 inverse sigma_3 sigma_1 read from top to bottom")


def free_tree():
    """The Cayley graph of the free group F_2 on x_1 and x_2, a tree of valence four, to depth four."""
    cx, cy = 150, 112
    parts, dots = [], []
    dirs = {0: (1, 0), 1: (0, -1), 2: (-1, 0), 3: (0, 1)}
    colors = {0: ACCENT, 2: ACCENT, 1: GOLD, 3: GOLD}

    def grow(x, y, came, length, depth):
        if depth == 0:
            return
        for d in range(4):
            if came is not None and d == (came + 2) % 4:
                continue
            dx, dy = dirs[d]
            nx, ny = x + dx * length, y + dy * length
            parts.append(line(x, y, nx, ny, colors[d], 2.2 if depth >= 3 else 1.6 if depth == 2 else 1.1))
            dots.append((nx, ny, depth))
            grow(nx, ny, d, length / 2, depth - 1)
    grow(cx, cy, None, 56, 4)
    parts += [circle(x, y, 3.2 if d >= 3 else 2.2 if d == 2 else 1.4, fill=INK, stroke=None) for x, y, d in dots]
    parts.append(circle(cx, cy, 4.4, fill=INK, stroke=None))
    parts += [label(cx + 28, cy - 12, "x_1", SMALL, ACCENT), label(cx - 14, cy - 30, "x_2", SMALL, GOLD),
              label(cx - 28, cy + 14, "x_1^{−1}", SMALL, ACCENT), label(cx + 22, cy + 30, "x_2^{−1}", SMALL, GOLD)]
    return svg("lie-groups-free-tree-figure", 224, parts,
               "The Cayley graph of the free group on x_1 and x_2, a tree in which every vertex has four neighbours")


def alcoves():
    """The reflecting lines of the affine Weyl group of type A_2-tilde, a triangular grid, with one alcove shaded."""
    cx, cy, side = 150, 106, 46
    h = side * math.sqrt(3) / 2
    parts = []
    radius = 100

    def inside(p):
        return math.hypot(p[0] - cx, p[1] - cy) <= radius + 0.5

    # the three families of lines, clipped to a disc
    for angle in (0, 60, 120):
        a = math.radians(angle)
        ux, uy = math.cos(a), math.sin(a)
        nx, ny = -uy, ux
        for k in range(-4, 5):
            off = k * h
            px, py = cx + nx * off, cy + ny * off
            if abs(off) >= radius:
                continue
            half = math.sqrt(radius * radius - off * off)
            parts.append(line(px - ux * half, py - uy * half, px + ux * half, py + uy * half, LINE_STRONG, THIN))
    # the fundamental alcove and its three neighbours
    p0, p1, p2 = (cx, cy), (cx + side, cy), (cx + side / 2, cy - h)
    parts.append(_polyline([p0, p1, p2], GOLD, 1.6, close=True, fill=GOLD, fill_opacity=0.35))
    neighbours = [(p0, p1, (cx + side / 2, cy + h)), (p0, p2, (cx - side / 2, cy - h)), (p1, p2, (cx + 3 * side / 2, cy - h))]
    for a, b, c in neighbours:
        parts.append(_polyline([a, b, c], ACCENT, THIN, close=True, fill=ACCENT, fill_opacity=0.16))
    parts += [label(cx + side / 2, cy - h / 3 + 1, "A", SMALL, INK),
              label(cx + side / 2, cy + h / 3 + 1, "s_1A", SMALL, ACCENT),
              label(cx, cy - 2 * h / 3 + 1, "s_2A", SMALL, ACCENT),
              label(cx + side, cy - 2 * h / 3 + 1, "s_0A", SMALL, ACCENT)]
    parts.append(circle(cx, cy, radius, fill="none", stroke=LINE, width=GUIDE))
    return svg("lie-groups-alcoves-figure", 214, parts,
               "The reflecting lines of the affine Weyl group of type A2 tilde, with an alcove A and its walls s_0, "
               "s_1, s_2")


def lattice_basis():
    """The integer lattice with the unit square and its image under a matrix of determinant one."""
    ox, oy, u = 64, 176, 36
    parts = []
    for i in range(-1, 6):
        for j in range(-1, 5):
            x, y = ox + i * u, oy - j * u
            if 10 < x < 290 and 6 < y < 206:
                parts.append(circle(x, y, 2.2, fill=MUTED, stroke=None))

    def at(a, b):
        return ox + a * u, oy - b * u
    parts.append(_polyline([at(0, 0), at(1, 0), at(1, 1), at(0, 1)], LINE_STRONG, THIN, close=True, fill=ACCENT,
                           fill_opacity=0.16))
    parts.append(_polyline([at(0, 0), at(2, 1), at(3, 2), at(1, 1)], LINE_STRONG, THIN, close=True, fill=GOLD,
                           fill_opacity=0.16))
    parts += [arrow(*at(0, 0), *at(1, 0), ACCENT, 2, head=8), arrow(*at(0, 0), *at(0, 1), ACCENT, 2, head=8),
              arrow(*at(0, 0), *at(2, 1), GOLD, 2, head=8), arrow(*at(0, 0), *at(1, 1), GOLD, 2, head=8)]
    parts += [label(at(1, 0)[0] + 2, at(1, 0)[1] + 15, "e_1", SMALL, ACCENT),
              label(at(0, 1)[0] - 16, at(0, 1)[1] + 6, "e_2", SMALL, ACCENT),
              label(at(2, 1)[0] + 22, at(2, 1)[1] + 4, "Ae_1", SMALL, GOLD),
              label(at(1, 1)[0] + 6, at(1, 1)[1] - 16, "Ae_2", SMALL, GOLD)]
    return svg("lie-groups-lattice-figure", 212, parts,
               "The integer lattice with the unit square spanned by e_1 and e_2 and the parallelogram of area one "
               "spanned by Ae_1 and Ae_2")


# ---------------------------------------------------------------- linear groups that keep a form, area, or angles

def _unit_square_image(matrix, ox, oy, u):
    """The corners of the unit square and of its image under a 2 x 2 matrix, in picture coordinates."""
    (a, b), (c, d) = matrix

    def at(x, y):
        return ox + u * x, oy - u * y
    return [at(0, 0), at(1, 0), at(1, 1), at(0, 1)], [at(0, 0), at(a, c), at(a + b, c + d), at(b, d)]


def determinant_one():
    """The unit square and its image under A = [[2, 3/2], [2/5, 4/5]], of determinant one, a parallelogram of the
    same area."""
    matrix = ((2, 1.5), (0.4, 0.8))
    assert abs(matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0] - 1) < 1e-12
    ox, oy, u = 40, 150, 62
    square, image = _unit_square_image(matrix, ox, oy, u)
    parts = [_polyline(square, ACCENT, 1.4, close=True, fill=ACCENT, fill_opacity=0.14),
             _polyline(image, GOLD, 1.8, close=True, fill=GOLD, fill_opacity=0.14)]
    parts += [arrow(ox, oy, *square[1], ACCENT, 2, head=8), arrow(ox, oy, *square[3], ACCENT, 2, head=8),
              arrow(ox, oy, *image[1], GOLD, 2.2, head=9), arrow(ox, oy, *image[3], GOLD, 2.2, head=9)]
    parts += [label(square[1][0] - 4, square[1][1] + 16, "e_1", SMALL, ACCENT),
              label(square[3][0] - 14, square[3][1] + 2, "e_2", SMALL, ACCENT),
              label(image[1][0] + 4, image[1][1] + 16, "Ae_1", SMALL, GOLD),
              label(image[3][0] - 2, image[3][1] - 15, "Ae_2", SMALL, GOLD)]
    # the area of each figure, written inside it
    parts += [label(ox + u * 0.55, oy - u * 0.62, "1", SMALL, ACCENT),
              label(sum(x for x, _ in image) / 4 + 6, sum(y for _, y in image) / 4 + 1, "1", SMALL, GOLD)]
    parts.append(label(240, 176, "\\rm{det} A = 1", SMALL + 1, INK))
    return svg("lie-groups-determinant-one-figure", 196, parts,
               "The unit square and its image under a matrix of determinant one, both of area one")


def symplectic_areas():
    """The standard symplectic form on R^4 as the sum of the signed areas that the projections of u and v span in the
    planes (x_1, y_1) and (x_2, y_2)."""
    u = (1.25, 0.25, 0.9, -0.3)
    v = (0.35, 1.0, 0.2, 0.85)
    parts = []
    s, oy = 46, 138
    for k, (cx, color) in enumerate(((44, ACCENT), (174, GOLD))):
        pu, pv = (u[2 * k], u[2 * k + 1]), (v[2 * k], v[2 * k + 1])
        assert pu[0] * pv[1] - pu[1] * pv[0] > 0

        def at(x, y, cx=cx):
            return cx + s * x, oy - s * y
        parts += [line(cx - 10, oy, cx + 96, oy, LINE_STRONG, GUIDE), line(cx, oy + 10, cx, oy - 82, LINE_STRONG, GUIDE)]
        quad = [at(0, 0), at(*pu), at(pu[0] + pv[0], pu[1] + pv[1]), at(*pv)]
        parts.append(_polyline(quad, color, 1.4, close=True, fill=color, fill_opacity=0.2))
        parts += [arrow(*at(0, 0), *at(*pu), color, 2, head=8), arrow(*at(0, 0), *at(*pv), color, 2, head=8)]
        mx, my = sum(x for x, _ in quad) / 4, sum(y for _, y in quad) / 4
        parts.append(label(mx, my, f"A_{k + 1}", SMALL, INK))
        (ux_, uy_), (vx_, vy_) = at(*pu), at(*pv)
        parts += [label(ux_ + 4, uy_ + (14 if pu[1] >= 0 else 12), "u", NOTE + 1, color),
                  label(vx_ - 9, vy_ - 6, "v", NOTE + 1, color)]
        parts += [label(cx + 100, oy + 1, f"x_{k + 1}", NOTE + 1, MUTED, anchor="start"),
                  label(cx + 4, oy - 90, f"y_{k + 1}", NOTE + 1, MUTED, anchor="start")]
    parts.append(label(150, 178, "ω(u, v) = A_1 + A_2", LABEL, INK))
    return svg("lie-groups-symplectic-areas-figure", 196, parts,
               "Two vectors u and v of four-dimensional space projected to the planes x_1 y_1 and x_2 y_2, where they "
               "span parallelograms of signed areas A_1 and A_2, whose sum is the symplectic form")


def compact_symplectic():
    """The compact symplectic group Sp(n), the quaternionic unitary matrices, as the intersection of the unitary group
    U(2n) and the complex symplectic group Sp_2n(C) when quaternions are written as pairs of complex numbers."""
    parts = []
    for cx, color in ((112, ACCENT), (188, GREEN)):
        parts.append(f'<ellipse cx="{cx}" cy="108" rx="92" ry="80" fill="{color}" fill-opacity="0.07" '
                     f'stroke="{color}" stroke-width="1.6"/>')
    parts += [label(66, 108, "\\rm{U}(2n)", LABEL, ACCENT), label(236, 108, "\\rm{Sp}_{2n}(ℂ)", LABEL, GREEN),
              label(150, 108, "\\rm{Sp}(n)", LABEL + 1, GOLD)]
    return svg("lie-groups-compact-symplectic-figure", 216, parts,
               "Two overlapping regions for the unitary group U(2n) and the complex symplectic group, whose overlap "
               "is the compact symplectic group Sp(n)")


def conformal():
    """An orthonormal frame on the unit circle and its image under a conformal orthogonal matrix, a rotation by 35
    degrees times the scaling by the square root of lambda = 4: the image frame is still orthogonal, on a larger
    circle."""
    cx, cy, r = 128, 104, 34
    big = r * math.sqrt(4)
    turn = 35
    parts = [line(cx - 92, cy, cx + 92, cy, LINE, GUIDE), line(cx, cy + 90, cx, cy - 90, LINE, GUIDE),
             circle(cx, cy, r, fill=ACCENT, stroke=ACCENT, width=1.4, fill_opacity=0.08),
             circle(cx, cy, big, fill="none", stroke=GOLD, width=1.4, dash="4 3")]

    def corner(angle, color):
        a, b = math.radians(-angle), math.radians(-angle - 90)
        p = (cx + 10 * math.cos(a), cy + 10 * math.sin(a))
        q = (p[0] + 10 * math.cos(b), p[1] + 10 * math.sin(b))
        w = (cx + 10 * math.cos(b), cy + 10 * math.sin(b))
        return _polyline([p, q, w], color, 1.2)
    for angle, radius, color, names in ((0, r, ACCENT, ("e_1", "e_2")), (turn, big, GOLD, ("Ae_1", "Ae_2"))):
        parts.append(corner(angle, color))
        for k, name in enumerate(names):
            x, y = polar(cx, cy, radius, -angle - 90 * k)
            parts.append(arrow(cx, cy, x, y, color, 2, head=8))
            if angle == 0:
                lx, ly = (cx + radius + 10, cy + 13) if k == 0 else (cx + 14, cy - radius - 8)
            else:
                lx, ly = polar(cx, cy, radius + 15, -angle - 90 * k)
                lx, ly = lx + (6 if k == 0 else 0), ly + (4 if k == 0 else 0)
            parts.append(label(lx, ly, name, SMALL, color))
    parts.append(label(254, 186, "A^{\\rm{T}}A = λI", SMALL + 1, INK))
    return svg("lie-groups-conformal-figure", 214, parts,
               "An orthonormal frame on the unit circle and its image under a conformal orthogonal matrix, a turned "
               "orthogonal frame on a larger circle")


def affine_grid():
    """The square grid on [-2, 0] x [0, 2] and its image under the affine map p -> Ap + b with A = [[1, 0.55],
    [-0.3, 0.9]] and b = (2.7, 0.1): parallel lines go to parallel lines, and the origin moves by b."""
    (a, b_), (c, d) = (1.0, 0.55), (-0.3, 0.9)
    shift = (2.7, 0.1)
    o, u = (100, 160), 36

    def at(x, y):
        return o[0] + u * x, o[1] - u * y

    def image(x, y):
        return at(a * x + b_ * y + shift[0], c * x + d * y + shift[1])
    parts = [_polyline([at(-2, 0), at(0, 0), at(0, 2), at(-2, 2)], None, 0, close=True, fill=ACCENT,
                       fill_opacity=0.1)]
    for k in range(3):
        parts += [line(*at(k - 2, 0), *at(k - 2, 2), ACCENT, 1.3), line(*at(-2, k), *at(0, k), ACCENT, 1.3)]
    corners = [image(-2, 0), image(0, 0), image(0, 2), image(-2, 2)]
    parts.append(_polyline(corners, None, 0, close=True, fill=GOLD, fill_opacity=0.12))
    for k in range(3):
        parts += [line(*image(k - 2, 0), *image(k - 2, 2), GOLD, 1.6), line(*image(-2, k), *image(0, k), GOLD, 1.6)]
    parts.append(arrow(*at(0, 0), *image(0, 0), MUTED, THIN, start_gap=5, end_gap=5, head=8, dash="4 3"))
    parts += [circle(*at(0, 0), 3, fill=INK, stroke=None), circle(*image(0, 0), 3, fill=INK, stroke=None)]
    mx, my = (at(0, 0)[0] + image(0, 0)[0]) / 2, (at(0, 0)[1] + image(0, 0)[1]) / 2
    parts.append(label(mx, my + 16, "b", LABEL, INK))
    parts.append(label(at(-1, 2)[0], at(-1, 2)[1] - 16, "p", LABEL, ACCENT))
    top = min(corners, key=lambda q: q[1])
    parts.append(label(top[0] + 4, top[1] - 16, "Ap + b", LABEL, GOLD))
    return svg("lie-groups-affine-grid-figure", 192, parts,
               "A square grid and its image under an affine map p to Ap + b, a grid of parallelograms moved by b")


def similar_triangles():
    """A triangle and its image under a similarity, turned by 30 degrees, scaled by 1.6, and translated, with its
    three angles marked by one, two, and three arcs in both."""
    tri = [(0, 0), (1.5, 0), (0.45, 1.0)]
    turn, scale, shift = math.radians(30), 1.6, (3.25, -0.55)
    o, u = (22, 102), 48

    def at(x, y):
        return o[0] + u * x, o[1] - u * y

    def move(x, y):
        return (scale * (x * math.cos(turn) - y * math.sin(turn)) + shift[0],
                scale * (x * math.sin(turn) + y * math.cos(turn)) + shift[1])
    parts = []
    for pts, color in ((tri, ACCENT), ([move(*q) for q in tri], GOLD)):
        screen = [at(*q) for q in pts]
        parts.append(_polyline(screen, color, 1.8, close=True, fill=color, fill_opacity=0.14))
        for k in range(3):
            p, q1, q2 = screen[k], screen[(k + 1) % 3], screen[(k + 2) % 3]
            a1, a2 = math.atan2(q1[1] - p[1], q1[0] - p[0]), math.atan2(q2[1] - p[1], q2[0] - p[0])
            if (a2 - a1) % (2 * math.pi) > math.pi:
                a1, a2 = a2, a1
            for extra in range(k + 1):
                rr = 11 + 3.2 * extra
                s = (p[0] + rr * math.cos(a1), p[1] + rr * math.sin(a1))
                e = (p[0] + rr * math.cos(a2), p[1] + rr * math.sin(a2))
                parts.append(path(f"M{s[0]:.1f},{s[1]:.1f} A{rr},{rr} 0 0 1 {e[0]:.1f},{e[1]:.1f}", color, 1.1))
    a, b = at(*tri[1]), at(*move(*tri[0]))
    parts.append(curved_arrow(a[0] - 6, a[1] - 34, (a[0] + b[0]) / 2, a[1] - 74, b[0] - 8, b[1] - 76, MUTED,
                              THIN, head=7, dash="4 3"))
    return svg("lie-groups-similar-triangles-figure", 164, parts,
               "A triangle and its image under a similarity, turned, enlarged, and moved, with equal angles marked")

FIGURES = [
    Figure("lie-groups-tangent", tangent_space, "A Lie group and its tangent space at the identity."),
    Figure("lie-groups-level-sets", level_sets, "A circle, a hyperbola, and an area kept by classical groups."),
    Figure("lie-groups-square", square_to_parallelogram, "An invertible matrix maps the unit square to a parallelogram."),
    Figure("lie-groups-projective", projective_lines, "A projective transformation permutes the lines through the origin."),
    Figure("lie-groups-rotation", rotated_frame, "A rotation turns a vector about an axis through the origin."),
    Figure("lie-groups-light-cone", light_cone, "The light cone, which every Lorentz transformation preserves."),
    Figure("lie-groups-su2-cover", su2_cover, "Opposite unit quaternions $q$ and $-q$ give the same rotation."),
    Figure("lie-groups-spin-cover", spin_cover, "Opposite elements $x$ and $-x$ of a spin group give the same rotation."),
    Figure("lie-groups-unitary", unitary_eigenvalues, "The eigenvalues of a unitary matrix lie on the unit circle."),
    Figure("lie-groups-rigid-motion", rigid_motion, "A rigid motion rotates a frame and translates its origin."),
    Figure("lie-groups-borel", lambda: triangular("borel"), "An invertible upper triangular matrix, with units on the diagonal."),
    Figure("lie-groups-unitriangular", lambda: triangular("unitriangular"),
           "An upper unitriangular matrix, with ones on the diagonal."),
    Figure("lie-groups-heisenberg", lambda: triangular("heisenberg"),
           "A Heisenberg matrix, with free entries in the first row and last column."),
    Figure("lie-groups-g2-roots", g2_roots, "The twelve roots of $G_2$, six short and six long."),
    Figure("lie-groups-braid", braid, "A braid on four strands, the word $\\sigma_1\\sigma_2^{-1}\\sigma_3\\sigma_1$."),
    Figure("lie-groups-free-tree", free_tree, "The Cayley graph of $F_2$, a tree of valence four."),
    Figure("lie-groups-alcoves", alcoves, "Reflecting lines and alcoves of the affine Weyl group $\\widetilde{A}_2$."),
    Figure("lie-groups-lattice", lattice_basis, "A matrix in $\\mathrm{SL}_2(\\mathbb{Z})$ maps one lattice basis to another."),
    Figure("lie-groups-determinant-one", determinant_one, "A matrix of determinant one keeps the area of the unit square."),
    Figure("lie-groups-symplectic-areas", symplectic_areas,
           "The symplectic form adds the signed areas in the planes $(x_i, y_i)$."),
    Figure("lie-groups-compact-symplectic", compact_symplectic,
           "$\\mathrm{Sp}(n)$ is the intersection of $\\mathrm{U}(2n)$ and $\\mathrm{Sp}_{2n}(\\mathbb{C})$."),
    Figure("lie-groups-conformal", conformal, "A conformal orthogonal matrix keeps right angles and scales lengths."),
    Figure("lie-groups-affine-grid", affine_grid, "An affine map $p \\mapsto Ap + b$ keeps parallel lines parallel."),
    Figure("lie-groups-similar-triangles", similar_triangles, "A similarity moves and scales a triangle, keeping its angles."),
]

OBJECTS = {
    "general-linear-groups": "lie-groups-square",
    "special-linear-groups": "lie-groups-determinant-one",
    "symplectic-groups": "lie-groups-symplectic-areas",
    "conformal-orthogonal-groups": "lie-groups-conformal",
    "affine-groups": "lie-groups-affine-grid",
    "similarity-groups": "lie-groups-similar-triangles",
    "projective-linear-groups": "lie-groups-projective",
    "orthogonal-groups": "lie-groups-rotation",
    "special-orthogonal-groups": "lie-groups-rotation",
    "rotation-group": "lie-groups-rotation",
    "indefinite-orthogonal-groups": "lie-groups-light-cone",
    "indefinite-special-orthogonal-groups": "lie-groups-light-cone",
    "lorentz-group": "lie-groups-light-cone",
    "unitary-groups": "lie-groups-unitary",
    "special-unitary-groups": "lie-groups-unitary",
    "special-unitary-group-su2": "lie-groups-su2-cover",
    "special-unitary-group-su3": "lie-groups-unitary",
    "compact-symplectic-groups": "lie-groups-compact-symplectic",
    "spin-groups": "lie-groups-spin-cover",
    "pin-groups": "lie-groups-spin-cover",
    "special-euclidean-groups": "lie-groups-rigid-motion",
    "rigid-motion-group": "lie-groups-rigid-motion",
    "borel-subgroups": "lie-groups-borel",
    "special-linear-borel-subgroups": "lie-groups-borel",
    "unitriangular-groups": "lie-groups-unitriangular",
    "heisenberg-groups": "lie-groups-heisenberg",
    "integral-heisenberg-group": "lie-groups-heisenberg",
    "compact-g2": "lie-groups-g2-roots",
    "split-g2": "lie-groups-g2-roots",
    "braid-groups": "lie-groups-braid",
    "artin-groups": "lie-groups-braid",
    "coxeter-groups": "lie-groups-alcoves",
    "affine-weyl-groups": "lie-groups-alcoves",
    "free-groups": "lie-groups-free-tree",
    "special-linear-groups-over-the-integers": "lie-groups-lattice",
}

FAMILIES = {
    "lie-groups": "lie-groups-tangent",
    "classical-lie-groups": "lie-groups-level-sets",
    "spin-and-pin-groups": "lie-groups-spin-cover",
    "euclidean-and-affine-groups": "lie-groups-rigid-motion",
    "triangular-and-heisenberg-groups": "lie-groups-unitriangular",
    "exceptional-lie-groups": "lie-groups-g2-roots",
    "infinite-finitely-generated-groups": "lie-groups-braid",
}
