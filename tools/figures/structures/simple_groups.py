"""Figures of the simple_groups share: Dynkin diagrams of the groups of Lie type with the diagram symmetries
behind the twisted groups, the icosahedron of the alternating group A_5, a regular polygon for the cyclic
groups, and one figure for each family of sporadic groups."""

import itertools
import math

from ..draw import (ACCENT, BG, GOLD, GREEN, INK, LABEL, LINE, LINE_STRONG, MUTED, NODE, PANEL, PANEL_STRONG, SMALL,
                    NOTE, STROKE, THIN, GUIDE, arrowhead, circle, curved_arrow, label, line, note, path, polar, rect,
                    svg)
from ..registry import Figure

NODE_R = 8


# ---------------------------------------------------------------- Dynkin diagrams

def _node(x, y, color=NODE, fill=PANEL):
    return circle(x, y, NODE_R, fill=fill, stroke=color, width=1.8)


def _bond(p, q, multiplicity=1, toward=None, color=LINE_STRONG):
    """A bond of a Dynkin diagram between the nodes p and q; a multiple bond points toward the short root."""
    (x1, y1), (x2, y2) = p, q
    length = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    nx, ny = -uy, ux
    sx, sy, tx, ty = x1 + ux * NODE_R, y1 + uy * NODE_R, x2 - ux * NODE_R, y2 - uy * NODE_R
    out = []
    offsets = {1: [0], 2: [-2.6, 2.6], 3: [-3.6, 0, 3.6]}[multiplicity]
    for o in offsets:
        out.append(line(sx + nx * o, sy + ny * o, tx + nx * o, ty + ny * o, color, 1.5))
    if toward is not None:
        # a chevron in the middle of the bond, pointing toward the short root
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        d = 1 if toward == q else -1
        tipx, tipy = mx + d * ux * 5, my + d * uy * 5
        w = 7 if multiplicity == 2 else 8.5
        out.append(path(f"M{tipx - d * ux * 9 + nx * w:.1f},{tipy - d * uy * 9 + ny * w:.1f} "
                        f"L{tipx:.1f},{tipy:.1f} L{tipx - d * ux * 9 - nx * w:.1f},{tipy - d * uy * 9 - ny * w:.1f}",
                        color, 1.5, join="round"))
    return "".join(out)


def _gap(p, q):
    """A dotted stretch of a diagram of variable rank."""
    (x1, y1), (x2, y2) = p, q
    return line(x1 + NODE_R + 3, y1, x2 - NODE_R - 3, y2, LINE_STRONG, 1.5, dash="1.5 5", cap="round")


def _labels(points, names, dy=20, color=MUTED):
    return "".join(label(x, y + dy, n, SMALL, color) for (x, y), n in zip(points, names))


def _arc(p, q, height, color=GOLD, both=True):
    """A curved arrow above (height < 0) or below the diagram from p to q, with heads at both ends."""
    (x1, y1), (x2, y2) = p, q
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2 + height
    out = curved_arrow(x1, y1 - math.copysign(NODE_R + 3, -height), cx, cy, x2, y2 - math.copysign(NODE_R + 3, -height),
                       color, 1.4, head=6)
    if both:
        angle = math.atan2(y1 - math.copysign(NODE_R + 3, -height) - cy, x1 - cx)
        out += arrowhead(x1, y1 - math.copysign(NODE_R + 3, -height), angle, color, 6)
    return out


def _chain(xs, y):
    return [(x, y) for x in xs]


def dynkin_classical(kind):
    """The diagrams A_n, B_n, C_n, D_n with a dotted stretch in the middle."""
    y = 66
    if kind == "D":
        pts = _chain([34, 82, 154, 202], y)
        fork = [(244, y - 30), (244, y + 30)]
        parts = [_bond(pts[0], pts[1]), _gap(pts[1], pts[2]), _bond(pts[2], pts[3]),
                 _bond(pts[3], fork[0]), _bond(pts[3], fork[1])]
        parts += [_node(*p) for p in pts + fork]
        parts += _labels(pts, ["α_1", "α_2", "α_{n-3}", "α_{n-2}"])
        parts += [label(268, y - 30, "α_{n-1}", SMALL, MUTED, anchor="start"), label(268, y + 30, "α_n", SMALL, MUTED, anchor="start")]
        return svg("dynkin-figure", 128, parts, "The Dynkin diagram of type D_n")
    pts = _chain([34, 86, 160, 212, 264], y)
    parts = [_bond(pts[0], pts[1]), _gap(pts[1], pts[2]), _bond(pts[2], pts[3])]
    if kind == "A":
        parts.append(_bond(pts[3], pts[4]))
    elif kind == "B":
        parts.append(_bond(pts[3], pts[4], 2, toward=pts[4]))
    else:
        parts.append(_bond(pts[3], pts[4], 2, toward=pts[3]))
    parts += [_node(*p) for p in pts]
    parts += _labels(pts, ["α_1", "α_2", "α_{n-2}", "α_{n-1}", "α_n"])
    return svg("dynkin-figure", 104, parts, f"The Dynkin diagram of type {kind}_n")


def _e_points(rank, y=52, step=40):
    x0 = (300 - (rank - 2) * step) / 2
    chain = _chain([x0 + k * step for k in range(rank - 1)], y)
    branch = (chain[2][0], y + 46)
    return chain, branch


def dynkin_e(rank):
    """The diagram E_6, E_7, or E_8, in Bourbaki's numbering with alpha_2 attached to alpha_4."""
    chain, branch = _e_points(rank)
    parts = [_bond(chain[k], chain[k + 1]) for k in range(len(chain) - 1)] + [_bond(chain[2], branch)]
    parts += [_node(*p) for p in chain + [branch]]
    names = ["α_1", "α_3", "α_4"] + [f"α_{k}" for k in range(5, rank + 1)]
    parts += [label(x, y - 20, n, SMALL, MUTED) for (x, y), n in zip(chain, names)]
    parts.append(label(branch[0] + 22, branch[1], "α_2", SMALL, MUTED, anchor="start"))
    return svg("dynkin-figure", 118, parts, f"The Dynkin diagram of type E{rank}")


def dynkin_f4(symmetry=False):
    y = 70
    pts = _chain([60, 120, 180, 240], y)
    parts = [_bond(pts[0], pts[1]), _bond(pts[1], pts[2], 2, toward=pts[2]), _bond(pts[2], pts[3])]
    if symmetry:
        parts += [_arc(pts[0], pts[3], -64), _arc(pts[1], pts[2], -34)]
    parts += [_node(*p) for p in pts[:2]] + [_node(*p, color=ACCENT) for p in pts[2:]]
    parts += _labels(pts, ["α_1", "α_2", "α_3", "α_4"])
    title = "The Dynkin diagram of type F4" + (", with the exchange of long and short roots" if symmetry else "")
    return svg("dynkin-figure", 112, parts, title)


def dynkin_rank2(kind, symmetry=False):
    y = 66 if symmetry else 52
    pts = _chain([110, 190], y)
    parts = [_bond(pts[0], pts[1], 2 if kind == "B" else 3, toward=pts[1] if kind == "B" else pts[0])]
    if symmetry:
        parts.append(_arc(pts[0], pts[1], -54))
    long_, short = (pts[0], pts[1]) if kind == "B" else (pts[1], pts[0])
    parts += [_node(*long_), _node(*short, color=ACCENT)]
    parts += [note(long_[0], y + 22, "long", NOTE, MUTED), note(short[0], y + 22, "short", NOTE, ACCENT)]
    title = f"The Dynkin diagram of type {kind}2" + (", with the exchange of long and short roots" if symmetry else "")
    return svg("dynkin-figure", y + 44, parts, title)


def dynkin_g2():
    return dynkin_rank2("G")


def folding_a():
    """The diagram A_5 with the symmetry reversing it."""
    y = 82
    pts = _chain([50, 100, 150, 200, 250], y)
    parts = [_bond(pts[k], pts[k + 1]) for k in range(4)]
    parts += [_arc(pts[0], pts[4], -70), _arc(pts[1], pts[3], -40)]
    parts += [_node(*p) for p in pts]
    parts += _labels(pts, ["α_1", "α_2", "α_3", "α_4", "α_5"])
    return svg("dynkin-figure", 116, parts, "The diagram A5 with the symmetry that reverses it")


def folding_d():
    """The diagram D_n with the symmetry exchanging its two end nodes."""
    y = 66
    pts = _chain([34, 82, 154, 202], y)
    fork = [(244, y - 30), (244, y + 30)]
    parts = [_bond(pts[0], pts[1]), _gap(pts[1], pts[2]), _bond(pts[2], pts[3]),
             _bond(pts[3], fork[0]), _bond(pts[3], fork[1])]
    cx = 278
    parts.append(curved_arrow(fork[0][0] + NODE_R + 2, fork[0][1], cx, y, fork[1][0] + NODE_R + 2, fork[1][1], GOLD, 1.4, head=6))
    parts.append(arrowhead(fork[0][0] + NODE_R + 2, fork[0][1], math.atan2(fork[0][1] - y, fork[0][0] + NODE_R + 2 - cx), GOLD, 6))
    parts += [_node(*p) for p in pts + fork]
    parts += _labels(pts, ["α_1", "α_2", "α_{n-3}", "α_{n-2}"])
    return svg("dynkin-figure", 128, parts, "The diagram Dn with the symmetry exchanging its two end nodes")


def triality():
    """The diagram D_4 with the triality symmetry permuting its three end nodes."""
    cx, cy, r = 150, 92, 58
    ends = [polar(cx, cy, r, a) for a in (-90, 30, 150)]
    parts = [_bond((cx, cy), e) for e in ends]
    for k in range(3):
        (x1, y1), (x2, y2) = ends[k], ends[(k + 1) % 3]
        a1, a2 = math.atan2(y1 - cy, x1 - cx), math.atan2(y2 - cy, x2 - cx)
        mid = (a1 + a2) / 2 + (math.pi if abs(a2 - a1) > math.pi else 0)
        mx, my = cx + (r + 34) * math.cos(mid), cy + (r + 34) * math.sin(mid)
        g = NODE_R + 4
        sx, sy = x1 + (mx - x1) / math.hypot(mx - x1, my - y1) * g, y1 + (my - y1) / math.hypot(mx - x1, my - y1) * g
        parts.append(curved_arrow(sx, sy, mx, my, x2, y2, GOLD, 1.4, head=6, end_gap=g))
    parts += [_node(cx, cy)] + [_node(*e) for e in ends]
    parts.append(label(cx + 18, cy + 4, "α_2", SMALL, MUTED, anchor="start"))
    return svg("dynkin-figure", 190, parts, "The diagram D4 with its triality symmetry of order three")


def folding_e6():
    """The diagram E_6 with the symmetry that reverses its long arm."""
    chain, branch = _e_points(6, y=78, step=48)
    parts = [_bond(chain[k], chain[k + 1]) for k in range(4)] + [_bond(chain[2], branch)]
    parts += [_arc(chain[0], chain[4], -66), _arc(chain[1], chain[3], -38)]
    parts += [_node(*p) for p in chain + [branch]]
    return svg("dynkin-figure", 140, parts, "The diagram E6 with the symmetry that reverses its long arm")


# ---------------------------------------------------------------- polyhedra and polygons

def icosahedron():
    """The icosahedron seen along a threefold axis, through the centre of its front face.

    The vertices are the cyclic permutations of (0, ±1, ±φ). Seen along the axis through (1, 1, 1), the front and back
    faces project to two triangles on a regular hexagon of radius 1/φ times that of the outline, a second regular
    hexagon on the same rays. Faces whose outward normal points to the viewer are shaded by its tilt, the edges of the
    back faces are dashed, and every vertex on the front half, the outline included, carries a dot."""
    phi = (1 + 5 ** 0.5) / 2
    verts = []
    for a in (-1, 1):
        for b in (-phi, phi):
            verts += [(0, a, b), (a, b, 0), (b, 0, a)]
    edges = [(i, j) for i in range(12) for j in range(i + 1, 12)
             if abs(sum((verts[i][k] - verts[j][k]) ** 2 for k in range(3)) - 4) < 1e-9]
    faces = [(i, j, k) for i, j, k in itertools.combinations(range(12), 3)
             if {(i, j), (j, k), (i, k)} <= set(edges)]
    assert len(edges) == 30 and len(faces) == 20

    # an orthonormal frame whose third vector is the threefold axis (1, 1, 1), towards the viewer, turned in the
    # picture plane so that a vertex of the front face points straight up
    s2, s3, s6 = 2 ** 0.5, 3 ** 0.5, 6 ** 0.5
    ex, ey, ez = (1 / s2, -1 / s2, 0), (1 / s6, 1 / s6, -2 / s6), (1 / s3, 1 / s3, 1 / s3)
    pts = [tuple(sum(a * b for a, b in zip(v, e)) for e in (ex, ey, ez)) for v in verts]
    top = max((p for p in pts if p[2] > 1), key=lambda p: p[1])
    turn = math.pi / 2 - math.atan2(top[1], top[0])
    pts = [(x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn), z) for x, y, z in pts]
    cx, cy = 150, 104
    s = 86 / max(math.hypot(x, y) for x, y, _ in pts)
    proj = [(cx + s * x, cy - s * y) for x, y, _ in pts]

    def depth(face):
        """The component towards the viewer of the unit outward normal, which points along the face's centroid."""
        c = [sum(verts[v][k] for v in face) for k in range(3)]
        return sum(a * b for a, b in zip(c, ez)) / math.sqrt(sum(a * a for a in c))
    front = [f for f in faces if depth(f) > 1e-9]
    seen = {tuple(sorted(pair)) for f in front for pair in itertools.combinations(f, 2)}
    parts = []
    for i, j in edges:
        if (i, j) not in seen:
            parts.append(line(*proj[i], *proj[j], LINE_STRONG, 1, dash="3 4"))
    for f in front:
        parts.append(path("M" + " L".join(f"{proj[v][0]:.1f},{proj[v][1]:.1f}" for v in f) + " z", None, 0,
                          fill=ACCENT, fill_opacity=0.04 + 0.22 * depth(f)))
    for i, j in sorted(seen):
        parts.append(line(*proj[i], *proj[j], ACCENT, 1.6, cap="round"))
    visible = {v for f in front for v in f}
    for v, (x, y) in enumerate(proj):
        if v not in visible:
            parts.append(circle(x, y, 1.8, fill=MUTED, stroke=None))
    for v in sorted(visible):
        parts.append(circle(*proj[v], 2.8, fill=INK, stroke=None))
    return svg("icosahedron-figure", 208, parts,
               "An icosahedron seen face on along a threefold axis, whose group of rotations is the alternating group A5")


def heptagon():
    """A regular heptagon with the rotation by one seventh of a turn."""
    cx, cy, r, p = 150, 104, 72, 7
    pts = [polar(cx, cy, r, -90 + 360 * k / p) for k in range(p)]
    parts = [path("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " z", LINE_STRONG, 1.6, fill=PANEL, fill_opacity=0.6)]
    (x0, y0), (x1, y1) = polar(cx, cy, r - 20, -78), polar(cx, cy, r - 20, -90 + 360 / p + 8)
    parts.append(curved_arrow(x0, y0, *polar(cx, cy, r - 6, -90 + 180 / p), x1, y1, GOLD, 1.6, head=7))
    for k, (x, y) in enumerate(pts):
        parts.append(circle(x, y, 4, fill=INK if k else GOLD, stroke=None))
        lx, ly = polar(cx, cy, r + 17, -90 + 360 * k / p)
        parts.append(label(lx, ly, "1" if k == 0 else ("g" if k == 1 else f"g^{k}"), SMALL, MUTED))
    parts.append(label(cx, cy, "g", LABEL, GOLD))
    return svg("heptagon-figure", 212, parts, "A regular heptagon rotated by the generator g of the cyclic group C7")


# ---------------------------------------------------------------- the sporadic groups

def octad():
    """The 24 points of the Steiner system S(5, 8, 24) in a 4 x 6 array, with two columns forming an octad."""
    cols, rows, cell = 6, 4, 34
    x0, y0 = (300 - cols * cell) / 2, 22
    parts = []
    for c in range(cols):
        for r in range(rows):
            x, y = x0 + c * cell, y0 + r * cell
            chosen = c in (0, 1)
            parts.append(rect(x + 2, y + 2, cell - 4, cell - 4, fill=GOLD if chosen else PANEL, stroke=LINE,
                              width=THIN, radius=4, fill_opacity=0.55 if chosen else None))
            parts.append(circle(x + cell / 2, y + cell / 2, 3.2, fill=INK if chosen else MUTED, stroke=None))
    for c in range(1, cols):
        if c % 2 == 0:
            parts.append(line(x0 + c * cell, y0 - 4, x0 + c * cell, y0 + rows * cell + 4, LINE_STRONG, 1.6))
    return svg("octad-figure", y0 * 2 + rows * cell, parts,
               "Twenty-four points in a four by six array, two columns of which form an octad of the Steiner system S(5, 8, 24)")


def leech_shells():
    """The shells of vectors of types 2, 3, and 4 of the Leech lattice, with the number of vectors in each."""
    cx, cy = 96, 104
    shells = [(34, "2", "196 560"), (56, "3", "16 773 120"), (78, "4", "398 034 000")]
    parts = []
    for k, (r, t, count) in enumerate(shells):
        color = [GOLD, ACCENT, GREEN][k]
        parts.append(circle(cx, cy, r, fill="none", stroke=color, width=1.6))
        y = 60 + 38 * k
        parts.append(line(194, y, 210, y, color, 2.4, cap="round"))
        parts.append(note(218, y - 7, f"type {t}", NOTE, color, anchor="start"))
        parts.append(note(218, y + 8, count, NOTE, MUTED, anchor="start"))
    parts.append(circle(cx, cy, 3.4, fill=INK, stroke=None))
    return svg("leech-figure", 208, parts,
               "Concentric shells of Leech lattice vectors of types 2, 3, and 4, with 196560, 16773120, and 398034000 vectors")


def y555():
    """The Coxeter diagram Y_555: a central node joined to three arms of five nodes."""
    cx, cy, step = 150, 122, 17
    parts, nodes = [], [(cx, cy)]
    names = "bcdef"
    for a in (-90, 30, 150):
        prev = (cx, cy)
        for k in range(1, 6):
            p = polar(cx, cy, step * k, a)
            parts.append(line(prev[0], prev[1], p[0], p[1], LINE_STRONG, 1.5))
            nodes.append(p)
            prev = p
    for k, (x, y) in enumerate(nodes):
        parts.append(circle(x, y, 5, fill=GOLD if k == 0 else PANEL, stroke=NODE if k else GOLD, width=1.5))
    parts.append(label(cx + 12, cy - 4, "a", SMALL, GOLD, anchor="start"))
    for a, i in ((-90, 1), (30, 2), (150, 3)):
        x, y = polar(cx, cy, step * 5 + 16, a)
        parts.append(label(x, y, f"f_{i}", SMALL, MUTED))
    return svg("y555-figure", 214, parts, "The Coxeter diagram Y555 of sixteen nodes, whose Coxeter group maps onto the Bimonster")


def pariahs():
    """The twenty sporadic groups that are sections of the Monster, and the six pariahs outside them."""
    parts = [rect(20, 20, 160, 150, fill=PANEL, stroke=LINE_STRONG, width=1.2, radius=18)]
    parts.append(label(100, 40, "𝕄", LABEL + 2, GOLD))
    for k in range(20):
        x, y = 44 + (k % 5) * 28, 66 + (k // 5) * 26
        color = [GOLD, ACCENT, GREEN][0 if k < 5 else 1 if k < 12 else 2]
        parts.append(circle(x, y, 5, fill=color, stroke=None))
    for k, n in enumerate(["J_1", "J_3", "J_4", "\\rm{O′N}", "\\rm{Ru}", "\\rm{Ly}"]):
        x, y = 222 + (k % 2) * 48, 46 + (k // 2) * 50
        parts.append(circle(x, y, 18, fill=PANEL_STRONG, stroke=MUTED, width=1.4))
        parts.append(label(x, y, n, SMALL, INK))
    return svg("pariah-figure", 190, parts,
               "Twenty sporadic groups inside the Monster and six pariahs outside it")


CLASS_COLORS = {"alternating": "#d7a4a4", "classical-chevalley": ACCENT, "chevalley": "#8fb3e3", "steinberg": GREEN,
                "classical-steinberg": "#b8d9a8", "suzuki": GOLD, "ree-tits": "#e3b07a", "cyclic": MUTED, "sporadic": "#c6a7e0"}


def periodic_table():
    """The layout of the periodic table of the finite simple groups: eighteen columns and two sporadic rows."""
    order = ["alternating", "classical-chevalley", "chevalley", "chevalley", "chevalley", "chevalley", "chevalley",
             "steinberg", "steinberg", "suzuki", "ree-tits", "ree-tits", "classical-chevalley", "classical-chevalley",
             "classical-chevalley", "classical-steinberg", "classical-steinberg", "cyclic"]
    cell, gap, x0, y0 = 14.5, 1.6, 9, 14
    parts = []
    for c, cls in enumerate(order):
        x = x0 + c * (cell + gap)
        rows = range(7) if c in (0, 1, 12, 13, 14, 15, 16, 17) else range(3, 7)
        for r in rows:
            if r == 0 and c not in (0, 17):
                continue
            color = CLASS_COLORS[cls] if r else (MUTED if c == 0 else CLASS_COLORS["cyclic"])
            parts.append(rect(x, y0 + r * (cell + gap), cell, cell, fill=color, stroke=None, radius=2,
                              fill_opacity=0.35 if r == 6 else 0.75))
    for r in range(2):
        for k in range(13):
            x = x0 + (2.5 + k) * (cell + gap)
            parts.append(rect(x, y0 + (7.6 + r) * (cell + gap), cell, cell, fill=CLASS_COLORS["sporadic"], stroke=None,
                              radius=2, fill_opacity=0.75))
    return svg("periodic-figure", y0 * 2 + 9.6 * (cell + gap), parts,
               "The periodic table of the finite simple groups, with eighteen family columns and two rows of sporadic groups")


FIGURES = [
    Figure("simple-groups-dynkin-a", lambda: dynkin_classical("A"), "The Dynkin diagram $A_n$ of the groups $A_n(q)$."),
    Figure("simple-groups-dynkin-b", lambda: dynkin_classical("B"), "The Dynkin diagram $B_n$ of the groups $B_n(q)$."),
    Figure("simple-groups-dynkin-c", lambda: dynkin_classical("C"), "The Dynkin diagram $C_n$ of the groups $C_n(q)$."),
    Figure("simple-groups-dynkin-d", lambda: dynkin_classical("D"), "The Dynkin diagram $D_n$ of the groups $D_n(q)$."),
    Figure("simple-groups-dynkin-e6", lambda: dynkin_e(6), "The Dynkin diagram $E_6$ of the groups $E_6(q)$."),
    Figure("simple-groups-dynkin-e7", lambda: dynkin_e(7), "The Dynkin diagram $E_7$ of the groups $E_7(q)$."),
    Figure("simple-groups-dynkin-e8", lambda: dynkin_e(8), "The Dynkin diagram $E_8$ of the groups $E_8(q)$."),
    Figure("simple-groups-dynkin-f4", dynkin_f4, "The Dynkin diagram $F_4$ of the groups $F_4(q)$."),
    Figure("simple-groups-dynkin-g2", dynkin_g2, "The Dynkin diagram $G_2$ of the groups $G_2(q)$."),
    Figure("simple-groups-folding-a", folding_a, "The symmetry of $A_n$ that twists ${}^2A_n(q^2)$."),
    Figure("simple-groups-folding-d", folding_d, "The symmetry of $D_n$ that twists ${}^2D_n(q^2)$."),
    Figure("simple-groups-triality", triality, "The triality of $D_4$ that twists ${}^3D_4(q^3)$."),
    Figure("simple-groups-folding-e6", folding_e6, "The symmetry of $E_6$ that twists ${}^2E_6(q^2)$."),
    Figure("simple-groups-isogeny-b2", lambda: dynkin_rank2("B", True), "Long and short roots of $B_2$ exchanged for ${}^2B_2(q)$."),
    Figure("simple-groups-isogeny-g2", lambda: dynkin_rank2("G", True), "Long and short roots of $G_2$ exchanged for ${}^2G_2(q)$."),
    Figure("simple-groups-isogeny-f4", lambda: dynkin_f4(True), "Long and short roots of $F_4$ exchanged for ${}^2F_4(q)$."),
    Figure("simple-groups-icosahedron", icosahedron, "The icosahedron, whose rotation group is $A_5$."),
    Figure("simple-groups-heptagon", heptagon, "The cyclic group $C_7$ rotating a regular heptagon."),
    Figure("simple-groups-octad", octad, "An octad of the Steiner system $S(5, 8, 24)$."),
    Figure("simple-groups-leech-shells", leech_shells, "Leech lattice vectors of types $2$, $3$, and $4$."),
    Figure("simple-groups-y555", y555, "The Coxeter diagram $Y_{555}$ of the Bimonster."),
    Figure("simple-groups-pariahs", pariahs, "Twenty sporadic groups inside the Monster, six pariahs outside."),
    Figure("simple-groups-periodic-table", periodic_table, "The periodic table of the finite simple groups."),
]

OBJECTS = {
    "cyclic-groups-of-prime-order": "simple-groups-heptagon",
    "alternating-groups": "simple-groups-icosahedron",
    "projective-special-linear-groups": "simple-groups-dynkin-a",
    "odd-dimensional-orthogonal-groups": "simple-groups-dynkin-b",
    "projective-symplectic-groups": "simple-groups-dynkin-c",
    "plus-type-orthogonal-groups": "simple-groups-dynkin-d",
    "chevalley-groups-e6": "simple-groups-dynkin-e6",
    "chevalley-groups-e7": "simple-groups-dynkin-e7",
    "chevalley-groups-e8": "simple-groups-dynkin-e8",
    "chevalley-groups-f4": "simple-groups-dynkin-f4",
    "chevalley-groups-g2": "simple-groups-dynkin-g2",
    "projective-special-unitary-groups": "simple-groups-folding-a",
    "minus-type-orthogonal-groups": "simple-groups-folding-d",
    "steinberg-triality-groups": "simple-groups-triality",
    "steinberg-groups-2e6": "simple-groups-folding-e6",
    "suzuki-groups": "simple-groups-isogeny-b2",
    "small-ree-groups": "simple-groups-isogeny-g2",
    "large-ree-groups": "simple-groups-isogeny-f4",
    "tits-group": "simple-groups-isogeny-f4",
    "monster-group": "simple-groups-y555",
    "baby-monster-group": "simple-groups-y555",
}

FAMILIES = {
    "groups": "simple-groups-icosahedron",
    "finite-simple-groups": "simple-groups-periodic-table",
    "simple-groups-of-lie-type": "simple-groups-dynkin-e8",
    "classical-chevalley-groups": "simple-groups-dynkin-a",
    "exceptional-chevalley-groups": "simple-groups-dynkin-e8",
    "steinberg-groups": "simple-groups-triality",
    "suzuki-and-ree-groups": "simple-groups-isogeny-b2",
    "sporadic-simple-groups": "simple-groups-pariahs",
    "mathieu-groups": "simple-groups-octad",
    "leech-lattice-groups": "simple-groups-leech-shells",
    "monster-section-groups": "simple-groups-y555",
    "pariah-groups": "simple-groups-pariahs",
    "simple-group-algebras": "fourier-transform",
}
