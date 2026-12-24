"""Figures of the representations share: the irreducible representations of SO(3) and SU(2) and their maps."""

import math

from ..draw import (ACCENT, GOLD, INK, LINE, LINE_STRONG, MUTED, SMALL, STROKE, THIN, GUIDE, arrow, circle,
                    curved_arrow, label, line, path, svg)
from ..registry import Figure


def angular_momentum_coupling():
    """Two angular momenta l and m and a total k, which close a triangle when |l - m| <= k <= l + m."""
    o = (46, 152)
    a = (166, 132)
    b = (210, 54)
    # the circle of possible totals: the tip of m swept around the tip of l
    r = math.dist(a, b)
    parts = [circle(a[0], a[1], r, fill="none", stroke=LINE, width=GUIDE, dash="3 4"),
             arrow(*o, *a, ACCENT, STROKE, head=9), arrow(*a, *b, ACCENT, STROKE, head=9),
             arrow(*o, *b, GOLD, 2, head=10),
             label((o[0] + a[0]) / 2 + 4, (o[1] + a[1]) / 2 + 16, "l", LABEL_SIZE, ACCENT),
             label((a[0] + b[0]) / 2 + 14, (a[1] + b[1]) / 2 + 6, "m", LABEL_SIZE, ACCENT),
             label((o[0] + b[0]) / 2 - 10, (o[1] + b[1]) / 2 - 12, "k", LABEL_SIZE, GOLD)]
    return svg("angular-momentum-coupling-figure", 232, parts,
               "Vectors of lengths l and m added head to tail, with the resulting vector of length k")


def spherical_harmonic():
    """The polar plot of |P_2(cos theta)| in a plane through the z-axis, the zonal harmonic of degree two."""
    cx, cy, scale = 150, 112, 92
    t0 = math.acos(1 / math.sqrt(3))

    def lobe(start, end):
        pts = []
        for i in range(41):
            t = start + (end - start) * i / 40
            r = abs(3 * math.cos(t) ** 2 - 1) / 2 * scale
            pts.append((cx + r * math.sin(t), cy - r * math.cos(t)))
        return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"
    parts = [line(cx, 14, cx, 210, LINE_STRONG, THIN), line(40, cy, 260, cy, LINE, GUIDE),
             label(cx + 12, 16, "z", SMALL, INK)]
    for start, end, color in ((-t0, t0, ACCENT), (math.pi - t0, math.pi + t0, ACCENT),
                              (t0, math.pi - t0, GOLD), (math.pi + t0, 2 * math.pi - t0, GOLD)):
        parts.append(path(lobe(start, end), color, STROKE, fill=color, fill_opacity=0.22))
    parts += [label(cx + 22, cy - 56, "+", 18, ACCENT), label(cx + 22, cy + 56, "+", 18, ACCENT),
              label(cx + 70, cy - 22, "−", 18, GOLD), label(cx - 70, cy - 22, "−", 18, GOLD)]
    return svg("spherical-harmonic-figure", 224, parts,
               "The zonal spherical harmonic of degree two, positive near the poles and negative near the equator")


def weight_ladder():
    """The weights m = -3/2, ..., 3/2 of the spin-3/2 representation, raised by e and lowered by f."""
    xs = [54, 118, 182, 246]
    y = 118
    names = ["y³", "xy²", "x²y", "x³"]
    weights = ["−3/2", "−1/2", "1/2", "3/2"]
    parts = [line(30, y, 270, y, LINE, GUIDE)]
    for x, nm, w in zip(xs, names, weights):
        parts += [circle(x, y, 6, fill=ACCENT, stroke=ACCENT), label(x, y + 28, nm, SMALL, INK),
                  label(x, y + 50, w, SMALL, MUTED)]
    for x1, x2 in zip(xs, xs[1:]):
        parts.append(curved_arrow(x1 + 4, y - 12, (x1 + x2) / 2, y - 48, x2 - 4, y - 12, GOLD, THIN, head=7))
        parts.append(curved_arrow(x2 - 4, y + 12, (x1 + x2) / 2, y + 2, x1 + 4, y + 12, LINE_STRONG, GUIDE, head=6))
    parts += [label(150, y - 50, "e = x∂_y", SMALL, GOLD)]
    return svg("weight-ladder-figure", 186, parts,
               "The monomials of the binary cubics in a row by weight, with e moving each to the next")


LABEL_SIZE = 17

FIGURES = [
    Figure("angular-momentum-coupling", angular_momentum_coupling,
           "Coupling degrees $l$ and $m$ into a total degree $k$."),
    Figure("spherical-harmonic", spherical_harmonic, "The zonal spherical harmonic of degree two."),
    Figure("weight-ladder", weight_ladder, "The weights of spin $3/2$, raised by $e$."),
]

OBJECTS = {
    "so3-irreducible-representations": "spherical-harmonic",
    "su2-irreducible-representations": "weight-ladder",
}

FAMILIES = {
    "rotation-group-representations": "angular-momentum-coupling",
}
