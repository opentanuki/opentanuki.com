"""Figures of part b of the algebras added for applications: matrix Lie algebras, the Lie algebras of physics and
robotics, and homogeneous transformation matrices. Draw with the primitives of ..draw, as the other figure modules
do, and list each figure here with a short caption."""

import math

from ..registry import Figure
from ..draw import (ACCENT, BG, GOLD, GREEN, INK, LABEL, LINE, LINE_STRONG, MUTED, PANEL, SMALL, STROKE, THIN, GUIDE,
                    arrow, arrowhead, circle, curved_arrow, label, line, path, polar, rect, svg)


def _cells(x0, y0, rows, columns, cell, fill, labels=None, size=SMALL):
    """A rows by columns matrix of rounded cells filled by fill(i, j) as (color, opacity), between thin brackets."""
    parts = []
    for i in range(rows):
        for j in range(columns):
            color, opacity = fill(i, j)
            parts.append(rect(x0 + j * cell + 1.5, y0 + i * cell + 1.5, cell - 3, cell - 3, fill=color, stroke=None,
                              radius=3, fill_opacity=opacity))
    for (i, j), (text, color) in (labels or {}).items():
        parts.append(label(x0 + (j + 0.5) * cell, y0 + (i + 0.5) * cell, text, size, color))
    w, h = columns * cell, rows * cell
    for x, d in ((x0 - 4, 5), (x0 + w + 4, -5)):
        parts.append(path(f"M{x + d},{y0 - 3} L{x},{y0 - 3} L{x},{y0 + h + 3} L{x + d},{y0 + h + 3}", INK, THIN))
    return "".join(parts)


# ---------------------------------------------------------------- gl_n

def gl_matrix_units():
    """[E_12, E_23] = E_13: the shared index 2 joins row 1 to column 3, while E_23 E_12 vanishes."""
    n, cell, y0 = 4, 14, 22
    xs = (26, 106, 222)

    def unit(i, j, color, shared=None):
        def fill(r, c):
            if (r, c) == (i, j):
                return color, 0.9
            if shared is not None and (r == shared[0] or c == shared[1]):
                return ACCENT, 0.24
            return ACCENT, 0.1
        return fill

    parts = [_cells(xs[0], y0, n, n, cell, unit(0, 1, ACCENT, (None, 1))),
             _cells(xs[1], y0, n, n, cell, unit(1, 2, ACCENT, (1, None))),
             _cells(xs[2], y0, n, n, cell, unit(0, 2, GOLD))]
    mid = y0 + n * cell / 2
    parts += [label(xs[0] - 15, mid, "[", 30, INK), label(xs[0] + n * cell + 12, mid + 8, ",", 22, INK),
              label(xs[1] + n * cell + 16, mid, "]", 30, INK), label(xs[1] + n * cell + 38, mid, "=", 20, INK)]
    ybot = y0 + n * cell + 20
    parts += [label(xs[0] + n * cell / 2, ybot, "E_{12}", LABEL, ACCENT),
              label(xs[1] + n * cell / 2, ybot, "E_{23}", LABEL, ACCENT),
              label(xs[2] + n * cell / 2, ybot, "E_{13}", LABEL, GOLD)]
    return svg("gl-matrix-units-figure", ybot + 16, parts,
               "The bracket of the matrix units E_12 and E_23, which is the matrix unit E_13")


# ---------------------------------------------------------------- so(3)

def so3_angular_velocity():
    """A point p circling the axis of the angular velocity omega, with its velocity omega x p tangent to the circle."""
    cx, cy, rx, ry = 150, 104, 92, 26
    origin = (cx, 186)
    top = (cx, 22)

    def on_ellipse(degrees):
        a = math.radians(degrees)
        return cx + rx * math.cos(a), cy + ry * math.sin(a)

    parts = [path(f"M{cx - rx},{cy} A{rx},{ry} 0 0 1 {cx + rx},{cy}", LINE_STRONG, THIN),
             path(f"M{cx - rx},{cy} A{rx},{ry} 0 0 0 {cx + rx},{cy}", LINE, GUIDE, dash="3 4"),
             line(*origin, cx, cy + ry + 2, LINE_STRONG, THIN),
             line(cx, cy - ry - 2, cx, cy + ry - 2, LINE, GUIDE, dash="2 3"),
             arrow(cx, cy - ry, *top, GOLD, 2, head=10),
             label(cx + 14, top[1] + 8, "ω", LABEL, GOLD)]
    # counterclockwise seen from the tip of omega, so that the front of the circle moves to the right
    t = 124
    p = on_ellipse(t)
    a = math.radians(t)
    tx, ty = rx * math.sin(a), -ry * math.cos(a)
    length = math.hypot(tx, ty)
    v = (p[0] + 62 * tx / length, p[1] + 62 * ty / length)
    parts += [arrow(*origin, *p, ACCENT, STROKE, head=9, end_gap=3),
              circle(*p, 3.5, fill=INK, stroke=None),
              arrow(*p, *v, GREEN, 2, head=9, start_gap=4),
              label(p[0] - 12, p[1] - 12, "p", LABEL, ACCENT),
              label(v[0] + 30, v[1] + 4, "ω × p", LABEL, GREEN),
              circle(*origin, 3, fill=INK, stroke=None)]
    return svg("so3-angular-velocity-figure", 204, parts,
               "A point p on a circle about the axis of the angular velocity omega, moving with velocity omega cross p")


# ---------------------------------------------------------------- su(2)

_PAULI = {"σ_1": (("0", "1"), ("1", "0")), "σ_2": (("0", "−\\rm{i}"), ("\\rm{i}", "0")),
          "σ_3": (("1", "0"), ("0", "−1"))}


def pauli_cycle():
    """The three Pauli matrices on a circle, oriented by the cyclic brackets of u_a = -(i/2) sigma_a."""
    cx, cy, radius, cell = 150, 124, 84, 24
    angles = {"σ_1": -90, "σ_2": 30, "σ_3": 150}
    parts = [circle(cx, cy, radius, fill="none", stroke=ACCENT, width=STROKE)]
    for start, end in (("σ_1", "σ_2"), ("σ_2", "σ_3"), ("σ_3", "σ_1")):
        middle = angles[start] + ((angles[end] - angles[start]) % 360) / 2
        x, y = polar(cx, cy, radius, middle)
        tangent = math.radians(middle + 90)
        parts.append(arrowhead(x + 4 * math.cos(tangent), y + 4 * math.sin(tangent), tangent, ACCENT, 10))
    for name, angle in angles.items():
        x, y = polar(cx, cy, radius, angle)
        x0, y0 = x - cell, y - cell
        parts.append(rect(x0 - 8, y0 - 6, 2 * cell + 16, 2 * cell + 12, fill=BG, stroke=None))
        entries = _PAULI[name]
        labels = {(i, j): (entries[i][j], INK) for i in range(2) for j in range(2)}
        parts.append(_cells(x0, y0, 2, 2, cell, lambda i, j: (GOLD if entries[i][j] != "0" else ACCENT,
                                                             0.32 if entries[i][j] != "0" else 0.1), labels))
        side = -1 if angle == 150 else 1
        lx = x + side * (cell + 22) if angle != -90 else x + cell + 24
        ly = y if angle != -90 else y
        parts.append(label(lx, ly, name, LABEL, GOLD))
    parts.append(label(cx, cy, "[u_1, u_2] = u_3", SMALL, MUTED))
    return svg("pauli-cycle-figure", 238, parts,
               "The three Pauli matrices on a circle, oriented by the cyclic brackets of their multiples u_a")


# ---------------------------------------------------------------- su(3)

def su3_octet():
    """The weights of the generators of su(3) in the coordinates (I_3, Y), stretched so that the roots form a hexagon."""
    cx, cy, unit = 150, 112, 78
    roots = {"E_{12}": (1, 0), "E_{21}": (-1, 0), "E_{13}": (0.5, 1), "E_{31}": (-0.5, -1),
             "E_{23}": (-0.5, 1), "E_{32}": (0.5, -1)}

    def point(i3, y):
        return cx + unit * i3, cy - unit * y * math.sqrt(3) / 2

    order = ["E_{12}", "E_{13}", "E_{23}", "E_{21}", "E_{31}", "E_{32}"]
    corners = [point(*roots[k]) for k in order]
    parts = [path("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in corners) + " z", ACCENT, THIN, fill=ACCENT,
                  fill_opacity=0.08),
             line(cx - unit, cy, cx + unit, cy, LINE, GUIDE, dash="2 3"),
             line(cx, cy - unit * math.sqrt(3) / 2, cx, cy + unit * math.sqrt(3) / 2, LINE, GUIDE, dash="2 3")]
    for key, (i3, y) in roots.items():
        x, yy = point(i3, y)
        parts.append(circle(x, yy, 5.5, fill=ACCENT, stroke=None))
        dx, dy = (x - cx), (yy - cy)
        d = math.hypot(dx, dy)
        parts.append(label(x + 22 * dx / d, yy + 18 * dy / d, key, SMALL, INK))
    parts += [circle(cx, cy, 9, fill="none", stroke=GOLD, width=STROKE), circle(cx, cy, 4.5, fill=GOLD, stroke=None),
              label(cx + 30, cy + 16, "λ_3, λ_8", SMALL, GOLD)]
    return svg("su3-octet-figure", 226, parts,
               "The six root vectors E_ij on a regular hexagon and the two Cartan elements at its centre")


# ---------------------------------------------------------------- se(3)

def se3_screw():
    """A helix about the axis of omega: every rigid motion is a rotation about an axis and a slide along it."""
    cx, start, radius, squash, rise = 136, 172, 70, 16, 7.6
    # a right-handed screw: the front of each turn, lower on the page, moves to the right as the helix rises,
    # and it ends at the front of its last turn
    end = 5.5 * math.pi
    steps = 240
    points = []
    for k in range(steps + 1):
        t = end * k / steps
        points.append((cx + radius * math.cos(t), start - rise * t - squash * math.sin(t), math.sin(t) < 0))
    parts = [line(cx, 204, cx, 34, LINE_STRONG, THIN)]
    # the back half of each turn is dashed, the front half solid
    runs, run, front = [], [], points[0][2]
    for x, y, is_front in points:
        run.append((x, y))
        if is_front != front:
            runs.append((front, run))
            run, front = [(x, y)], is_front
    runs.append((front, run[:-2]))
    for is_front, points_run in runs:
        parts.append(path("M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in points_run), ACCENT if is_front else LINE_STRONG,
                          2 if is_front else THIN, dash=None if is_front else "3 4"))
    (ax, ay), (bx, by) = run[-4], run[-1]
    parts.append(arrowhead(bx, by, math.atan2(by - ay, bx - ax), ACCENT, 9))
    parts += [arrow(cx, 40, cx, 10, GOLD, 2, head=10), label(cx - 15, 20, "ω", LABEL, GOLD),
              arrow(cx + radius + 34, 150, cx + radius + 34, 88, GREEN, 2, head=9),
              label(cx + radius + 48, 120, "v", LABEL, GREEN)]
    return svg("se3-screw-figure", 212, parts,
               "A helix about the axis of the angular velocity omega, with the linear velocity v along the axis")


# ---------------------------------------------------------------- the Lorentz algebra

def lorentz_boost():
    """A spacetime diagram: the light cone, the hyperbola t^2 - x^2 = 1, and the axes tilted by a boost."""
    cx, cy, unit = 150, 118, 46
    reach = 96
    parts = [line(cx - reach - 10, cy, cx + reach + 10, cy, LINE_STRONG, THIN),
             line(cx, cy + reach, cx, cy - reach - 6, LINE_STRONG, THIN),
             label(cx + reach + 18, cy, "x", LABEL, MUTED), label(cx + 12, cy - reach - 8, "t", LABEL, MUTED),
             line(cx - reach, cy + reach, cx + reach, cy - reach, GOLD, THIN, dash="4 4"),
             line(cx - reach, cy - reach, cx + reach, cy + reach, GOLD, THIN, dash="4 4")]
    # the upper branch of t^2 - x^2 = 1
    hyperbola = []
    for k in range(61):
        s = -1.55 + 3.1 * k / 60
        hyperbola.append((cx + unit * math.sinh(s), cy - unit * math.cosh(s)))
    parts.append(path("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in hyperbola), ACCENT, 2))
    # the boosted time and space axes, symmetric about the light cone
    rapidity = 0.55
    tx, ty = math.sinh(rapidity), math.cosh(rapidity)
    end = reach * 0.92 / ty
    parts += [line(cx - tx * end, cy + ty * end, cx + tx * end, cy - ty * end, GREEN, STROKE),
              line(cx - ty * end, cy + tx * end, cx + ty * end, cy - tx * end, GREEN, STROKE),
              label(cx + tx * end + 12, cy - ty * end + 4, "t′", LABEL, GREEN),
              label(cx + ty * end + 6, cy - tx * end - 12, "x′", LABEL, GREEN)]
    # an event on the hyperbola carried by the boost to the next one
    p = (cx, cy - unit)
    q = (cx + unit * tx, cy - unit * ty)
    parts += [circle(*p, 3.5, fill=INK, stroke=None), circle(*q, 3.5, fill=INK, stroke=None),
              curved_arrow(p[0] + 5, p[1] - 3, (p[0] + q[0]) / 2 + 2, p[1] - 9, q[0] - 4, q[1] + 1, INK, THIN, head=6)]
    return svg("lorentz-boost-figure", 232, parts,
               "A spacetime diagram with the light cone, a hyperbola of constant interval, and the axes tilted by a boost")


# ---------------------------------------------------------------- homogeneous transformations

def homogeneous_matrix():
    """The block matrix (A t; 0 1) times the homogeneous coordinates (p, 1) gives (Ap + t, 1)."""
    cell, y0 = 21, 16
    x_matrix, x_point, x_image = 18, 136, 214

    def block(i, j):
        if i == 3:
            return (GOLD, 0.5) if j == 3 else (ACCENT, 0.06)
        return (GOLD, 0.75) if j == 3 else (ACCENT, 0.45)

    labels = {(3, 0): ("0", MUTED), (3, 1): ("0", MUTED), (3, 2): ("0", MUTED), (3, 3): ("1", INK),
              (1, 1): ("A", INK), (1, 3): ("t", INK)}
    parts = [_cells(x_matrix, y0, 4, 4, cell, block, labels, LABEL),
             label(x_matrix + 4 * cell + 17, y0 + 2 * cell, "·", 22, INK),
             _cells(x_point, y0, 4, 1, cell, lambda i, j: (ACCENT, 0.3) if i < 3 else (GOLD, 0.5),
                    {(1, 0): ("p", INK), (3, 0): ("1", INK)}, LABEL),
             label(x_point + cell + 28, y0 + 2 * cell, "=", 20, INK),
             _cells(x_image, y0, 4, 1, cell, lambda i, j: (GREEN, 0.4) if i < 3 else (GOLD, 0.5),
                    {(3, 0): ("1", INK)}, LABEL),
             label(x_image + cell + 10, y0 + 1.5 * cell, "Ap + t", SMALL, GREEN, anchor="start")]
    return svg("homogeneous-matrix-figure", y0 + 4 * cell + 18, parts,
               "A four by four matrix with blocks A and t above the row 0, 0, 0, 1, applied to the point (p, 1)")


FIGURES = [
    Figure("gl-matrix-units", gl_matrix_units, "Matrix units bracket along a shared index."),
    Figure("so3-angular-velocity", so3_angular_velocity, "An angular velocity $\\omega$ moves $p$ with velocity $\\omega \\times p$."),
    Figure("pauli-cycle", pauli_cycle, "The Pauli matrices, whose multiples $u_a$ bracket cyclically."),
    Figure("su3-octet", su3_octet, "The weights of the eight generators, the eightfold way."),
    Figure("se3-screw", se3_screw, "A twist moves a rigid body along a screw."),
    Figure("lorentz-boost", lorentz_boost, "A boost moves events along hyperbolas inside the light cone."),
    Figure("homogeneous-matrix", homogeneous_matrix, "A homogeneous transformation acting on the point $(p, 1)$."),
]
OBJECTS = {"general-linear-lie-algebras": "gl-matrix-units", "so3-lie-algebra": "so3-angular-velocity",
           "su2-lie-algebra": "pauli-cycle", "su3-lie-algebra": "su3-octet", "se3-lie-algebra": "se3-screw",
           "lorentz-lie-algebra": "lorentz-boost", "homogeneous-transformation-matrices": "homogeneous-matrix"}
