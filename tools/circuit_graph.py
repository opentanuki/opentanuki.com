"""Static drawings of circuits, generated at build time from their parsed program files.

A circuit of at most FULL_GRAPH_LIMIT operations is drawn node by node with its inputs at the top and its outputs at
the bottom. A bilinear circuit is drawn in three bands: the linear forms of the first input on the left and of the
second on the right, all products in one row, and the combinations of the products below them. Any other circuit is
layered by the longest path from the inputs. Long edges pass through dummy points, one in each layer they cross, so
that no edge runs through a node, and barycenter sweeps order each layer to reduce crossings. A larger circuit is
summarized by the number of operations of each kind in each band.

The limit of 400 operations follows from the spacing of the drawing. A circuit of that size spans thirty or more
layers and dozens of slots per layer, a drawing thousands of pixels on a side with about a thousand edge segments, in
which no node can be read at a scale that shows much of the drawing, while the inline SVG and its highlight rules
pass a few hundred kilobytes.
"""

from collections import defaultdict
from fractions import Fraction
from html import escape
import math

# above this many operations the page shows the band summary
FULL_GRAPH_LIMIT = 400

LAYER_GAP = 66
MARGIN = 18
NODE_GAP = 20
DUMMY_GAP = 9
GROUP_GAP = 34
SIZES = {"input": (40, 22), "output": (40, 22), "add": (22, 22), "product": (22, 22), "scale": (30, 20),
         "dummy": (0, 0)}
KINDS = {"input": "Input", "add": "Addition or subtraction", "product": "Product of two values",
         "scale": "Multiplication by a constant", "output": "Output"}
VULGAR = {Fraction(1, 2): "½", Fraction(1, 3): "⅓", Fraction(2, 3): "⅔", Fraction(1, 4): "¼", Fraction(3, 4): "¾",
          Fraction(1, 8): "⅛"}


def factor_label(c):
    """The label of a multiplication by |c|, such as ×2 or ½."""
    c = abs(Fraction(c))
    if c in VULGAR:
        return VULGAR[c]
    return f"×{c.numerator}" if c.denominator == 1 else f"×{c.numerator}/{c.denominator}"


class Node:
    def __init__(self, nid, kind, label, title, href, line=None, group=None, key=None):
        self.id, self.kind, self.label, self.title, self.href = nid, kind, label, title, href
        self.line, self.group, self.key = line, group, key
        self.layer = 0
        self.x = 0.0
        self.badge = None
        self.width, self.height = SIZES[kind]


def build(program, circuits):
    """Nodes and edges of a program. A copy y = x adds no node, and each output gets a box of its own."""
    nodes, edges, alias = {}, [], {}
    defining = {line.name: line for line in program.lines}
    for group, names in enumerate(program.inputs):
        for name in names:
            node = Node(f"n-{name}", "input", name, f"input {name}", f"#L{program.input_lines[group]}",
                        group=group, key=name)
            nodes[node.id] = node
            alias[name] = node.id
    for line in program.lines:
        if line.is_copy:
            alias[line.name] = alias[line.terms[0][1]]
            continue
        nid = f"n{line.number}"
        if line.is_product:
            node = Node(nid, "product", "×", line.text, f"#L{line.number}", line.number, key=line.name)
            if line.coefficient != 1:
                node.badge = ("−" if line.coefficient < 0 else "") + (factor_label(line.coefficient)
                                                                      if abs(line.coefficient) != 1 else "")
            for factor in line.factors:
                edges.append([alias[factor], nid, Fraction(1)])
        elif len(line.terms) == 1 and abs(line.terms[0][0]) != 1:
            c, name = line.terms[0]
            node = Node(nid, "scale", factor_label(c), line.text, f"#L{line.number}", line.number, key=line.name)
            edges.append([alias[name], nid, Fraction(1 if c > 0 else -1)])
        else:
            label = "+" if len(line.terms) > 1 else "−"
            node = Node(nid, "add", label, line.text, f"#L{line.number}", line.number, key=line.name)
            # a circle grows with its number of terms, so that their edges and signs have room
            node.width = node.height = 22 + 6 * max(0, len(line.terms) - 2)
            for c, name in line.terms:
                # a lone negation shows its sign inside the circle
                edges.append([alias[name], nid, Fraction(c) if len(line.terms) > 1 else Fraction(1)])
        nodes[nid] = node
        alias[line.name] = nid
    for j, name in enumerate(program.outputs):
        line = defining.get(name)
        href = f"#L{line.number}" if line else f"#L{program.output_line}"
        title = f"output {name}" + (f": {line.text}" if line and line.is_copy else "")
        node = Node(f"n-out{j}", "output", name, title, href, key=name)
        nodes[node.id] = node
        edges.append([alias[name], node.id, Fraction(1)])
    return nodes, edges


def assign_layers(nodes, edges, bands):
    preds = defaultdict(list)
    for u, v, _ in edges:
        preds[v].append(u)
    order = list(nodes)
    if bands:
        encoding = 0
        for nid in order:
            node = nodes[nid]
            band = bands.get(node.key, (None,))[0] if node.kind != "output" else "output"
            if node.kind == "input":
                node.layer = 0
            elif band == "encoding":
                node.layer = 1 + max(nodes[p].layer for p in preds[nid])
                node.group = bands[node.key][1]
                encoding = max(encoding, node.layer)
        row = encoding + 1
        for nid in order:
            node = nodes[nid]
            band = bands.get(node.key, (None,))[0]
            if node.kind == "product":
                node.layer = row
            elif node.kind not in ("input", "output") and band != "encoding":
                node.layer = 1 + max(nodes[p].layer for p in preds[nid])
        return row
    for nid in order:
        node = nodes[nid]
        if node.kind not in ("input", "output"):
            node.layer = 1 + max(nodes[p].layer for p in preds[nid])
    return None


def isotonic(desired, gaps, weights):
    """Positions in the given order, each at least the gap from the previous one, nearest to the desired positions
    in weighted least squares, by pooling adjacent violators."""
    offsets = [0.0]
    for gap in gaps:
        offsets.append(offsets[-1] + gap)
    blocks = []
    for y, w in zip((d - o for d, o in zip(desired, offsets)), weights):
        blocks.append([y * w, w, 1])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
            s, w2, n = blocks.pop()
            blocks[-1][0] += s
            blocks[-1][1] += w2
            blocks[-1][2] += n
    fit = []
    for s, w, n in blocks:
        fit.extend([s / w] * n)
    return [f + o for f, o in zip(fit, offsets)]


def layout(program, analysis, circuits):
    """Positions of every node and the points of every edge."""
    nodes, edges = build(program, circuits)
    bands = circuits.stage_of(program, analysis) if analysis.bilinear and len(program.inputs) == 2 else None
    row = assign_layers(nodes, edges, bands)
    bottom = max((n.layer for n in nodes.values() if n.kind != "output"), default=0) + 1
    for node in nodes.values():
        if node.kind == "output":
            node.layer = bottom
    # dummy points carry long edges through the layers between their ends
    chains = []
    for index, (u, v, c) in enumerate(edges):
        chain = [u]
        for layer in range(nodes[u].layer + 1, nodes[v].layer):
            dummy = Node(f"d{index}-{layer}", "dummy", "", "", "")
            dummy.layer = layer
            # above the products a dummy point stays on the side of the input it carries
            if bands and layer < row:
                dummy.group = nodes[u].group
            nodes[dummy.id] = dummy
            chain.append(dummy.id)
        chain.append(v)
        chains.append(chain)
    preds, succs = defaultdict(list), defaultdict(list)
    for chain in chains:
        for a, b in zip(chain, chain[1:]):
            preds[b].append(a)
            succs[a].append(b)
    layers = defaultdict(list)
    for nid, node in nodes.items():
        layers[node.layer].append(nid)

    def grouped(layer):
        return layer == 0 or bool(bands) and layer < row

    def gaps(ids, layer):
        out = []
        for a, b in zip(ids, ids[1:]):
            na, nb = nodes[a], nodes[b]
            gap = (na.width + nb.width) / 2 + (DUMMY_GAP if "dummy" in (na.kind, nb.kind) else NODE_GAP)
            if grouped(layer) and na.group != nb.group:
                gap += GROUP_GAP
            out.append(gap)
        return out

    def place(layer, desired):
        ids = layers[layer]
        weights = [0.4 if nodes[i].kind == "dummy" else 1.0 for i in ids]
        for i, x in zip(ids, isotonic(desired, gaps(ids, layer), weights)):
            nodes[i].x = x

    created = {nid: k for k, nid in enumerate(nodes)}
    for layer, ids in layers.items():
        ids.sort(key=lambda i: (nodes[i].group if grouped(layer) and nodes[i].group is not None else 0, created[i]))
        place(layer, [0.0] * len(ids))
    top, last = 0, bottom
    for sweep in range(10):
        downward = sweep % 2 == 0
        sequence = range(top + 1, last + 1) if downward else range(last - 1, top - 1, -1)
        for layer in sequence:
            ids = layers[layer]
            neighbors = preds if downward else succs

            def center(i):
                others = neighbors[i]
                return sum(nodes[o].x for o in others) / len(others) if others else nodes[i].x

            if layer not in (top, last) and sweep < 8:
                ids.sort(key=lambda i: (nodes[i].group if grouped(layer) and nodes[i].group is not None else 0,
                                        center(i), nodes[i].x))
            place(layer, [center(i) for i in ids])
    left = min(n.x - n.width / 2 for n in nodes.values())
    right = max(n.x + n.width / 2 for n in nodes.values())
    for node in nodes.values():
        node.x += MARGIN - left
    width = right - left + 2 * MARGIN
    height = 2 * MARGIN + last * LAYER_GAP + 24
    return nodes, edges, chains, width, height, row


def y_of(node):
    return MARGIN + 12 + node.layer * LAYER_GAP


def entry_points(nodes, chains):
    """Where each edge enters its target, spread over the top of the shape in the order of the edges' sources."""
    incoming = defaultdict(list)
    for index, chain in enumerate(chains):
        incoming[chain[-1]].append(index)
    points = {}
    for nid, indices in incoming.items():
        node = nodes[nid]
        indices.sort(key=lambda i: nodes[chains[i][-2]].x)
        k = len(indices)
        for rank, index in enumerate(indices):
            t = 0 if k == 1 else rank / (k - 1) - 0.5
            cx, cy = node.x, y_of(node)
            if node.kind == "add":
                angle = t * 2.0  # radians, about 57 degrees either side
                r = node.width / 2
                points[index] = (cx + r * math.sin(angle), cy - r * math.cos(angle))
            elif node.kind == "scale":
                points[index] = (cx, cy - node.height / 2)
            else:
                points[index] = (cx + t * (node.width - 8), cy - node.height / 2)
    return points


def exit_points(nodes, chains):
    """Where each edge leaves its source, spread over the bottom of the shape in the order of the edges' next points,
    so that edges from one node separate at once."""
    outgoing = defaultdict(list)
    for index, chain in enumerate(chains):
        outgoing[chain[0]].append(index)
    points = {}
    for nid, indices in outgoing.items():
        node = nodes[nid]
        indices.sort(key=lambda i: nodes[chains[i][1]].x)
        k = len(indices)
        cx, cy = node.x, y_of(node)
        for rank, index in enumerate(indices):
            t = 0 if k == 1 else rank / (k - 1) - 0.5
            if node.kind == "add":
                angle = t * 1.6
                r = node.width / 2
                points[index] = (cx + r * math.sin(angle), cy + r * math.cos(angle))
            elif node.kind == "scale":
                points[index] = (cx, cy + node.height / 2)
            else:
                points[index] = (cx + t * (node.width - 8), cy + node.height / 2)
    return points


def curve(points):
    (x0, y0), out = points[0], [f"M{points[0][0]:.1f},{points[0][1]:.1f}"]
    for x1, y1 in points[1:]:
        dy = (y1 - y0) / 2
        out.append(f"C{x0:.1f},{y0 + dy:.1f} {x1:.1f},{y1 - dy:.1f} {x1:.1f},{y1:.1f}")
        x0, y0 = x1, y1
    return " ".join(out)


def bezier(p0, p1, t):
    (x0, y0), (x1, y1) = p0, p1
    dy = (y1 - y0) / 2
    c0, c1 = (x0, y0 + dy), (x1, y1 - dy)
    s = 1 - t
    return (s ** 3 * x0 + 3 * s * s * t * c0[0] + 3 * s * t * t * c1[0] + t ** 3 * x1,
            s ** 3 * y0 + 3 * s * s * t * c0[1] + 3 * s * t * t * c1[1] + t ** 3 * y1)


def shape(node):
    x, y, w, h = node.x, y_of(node), node.width, node.height
    if node.kind == "add":
        return f'<circle class="cg-shape" cx="{x:.1f}" cy="{y:.1f}" r="{w / 2:.1f}"/>'
    if node.kind == "scale":
        return (f'<polygon class="cg-shape" points="{x:.1f},{y - h / 2:.1f} {x + w / 2:.1f},{y:.1f} '
                f'{x:.1f},{y + h / 2:.1f} {x - w / 2:.1f},{y:.1f}"/>')
    radius = 7 if node.kind == "input" else 2
    return (f'<rect class="cg-shape" x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w}" height="{h}" '
            f'rx="{radius}"/>')


# places for a diamond along a stretch of its edge, first a little below the middle, where edges into nearby
# nodes have begun to separate
SPOTS = sorted((k / 20 for k in range(2, 19)), key=lambda t: abs(t - 0.6))


def diamond(x, y, label, extra=""):
    w, h = 26, 16
    return (f'<g class="cg-coef{extra}"><polygon class="cg-shape" points="{x:.1f},{y - h / 2:.1f} {x + w / 2:.1f},'
            f'{y:.1f} {x:.1f},{y + h / 2:.1f} {x - w / 2:.1f},{y:.1f}"/>'
            f'<text class="cg-label cg-small" x="{x:.1f}" y="{y:.1f}">{escape(label)}</text></g>')


def svg(program, analysis, circuits, title):
    """The full drawing of a circuit as inline SVG, with the style rules that link its nodes to the program lines."""
    nodes, edges, chains, width, height, row = layout(program, analysis, circuits)
    entries, exits = entry_points(nodes, chains), exit_points(nodes, chains)
    paths, marks, placed = [], [], []
    for node in nodes.values():
        if node.kind != "dummy":
            placed.append((node.x, y_of(node), node.width / 2, node.height / 2))

    def free(x, y, w, h):
        return all(abs(x - a) >= w + b or abs(y - c) >= h + d for a, c, b, d in placed)

    for index, ((u, v, c), chain) in enumerate(zip(edges, chains)):
        points = [exits[index]] + [(nodes[d].x, y_of(nodes[d])) for d in chain[1:-1]]
        points.append(entries[index])
        paths.append(f'<path class="cg-edge e-{u} e-{v}" d="{curve(points)}"/>')
        if abs(c) != 1:
            # the diamond sits on the last stretch of its edge, where it overlaps no node or other diamond
            spots = [bezier(points[-2], points[-1], t) for t in SPOTS]
            if len(points) > 2:
                spots += [bezier(points[-3], points[-2], t) for t in (0.5, 0.3, 0.7)]
            x, y = next((spot for spot in spots if free(*spot, 13, 8)), spots[0])
            placed.append((x, y, 13, 8))
            marks.append(diamond(x, y, factor_label(c)))
        if c < 0:
            # a minus sign beside the edge where it enters, on the side away from where the edge comes from
            (x0, y0), (x1, y1) = points[-2], points[-1]
            side = 1 if x0 <= x1 else -1
            target = nodes[v]
            if target.kind == "add":
                # just outside the circle, beside the edge
                r = target.width / 2 + 6
                ux, uy = (x1 - target.x) / (r - 6), (y1 - y_of(target)) / (r - 6)
                mx, my = target.x + r * ux + side * 5, round(y_of(target) + r * uy - 2) + 0.5
            else:
                mx, my = x1 + side * 8, round(y1 - 7) + 0.5
            marks.append(f'<path class="cg-sign" d="M{mx - 4:.1f},{my:.1f}h8"/>')
    shapes = []
    for node in nodes.values():
        if node.kind == "dummy":
            continue
        x, y = node.x, y_of(node)
        badge = ""
        if node.badge:
            badge = diamond(x + 15, y + 12, node.badge, " cg-badge")
        label_class = "cg-label" if node.kind in ("input", "output") else "cg-label cg-symbol"
        shapes.append(f'<a class="cg-node cg-{node.kind}" id="{node.id}" href="{node.href}">'
                      f'<title>{escape(node.title)}</title>{shape(node)}'
                      f'<text class="{label_class}" x="{x:.1f}" y="{y:.1f}">{escape(node.label)}</text>{badge}</a>')
    body = (f'<svg class="cg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height:.0f}" '
            f'width="{width:.0f}" height="{height:.0f}" aria-labelledby="cg-title">'
            f'<title id="cg-title">{escape(title)}</title><g>{"".join(paths)}</g><g>{"".join(marks)}</g>'
            f'<g>{"".join(shapes)}</g></svg>')
    return body, highlight_rules(program, nodes)


def highlight_rules(program, nodes):
    """Style rules that highlight a node, its edges, and its program line together when either is the target. The
    viewer script marks the page cg-live and highlights the selection itself, so these rules apply without it."""
    node_rules, line_rules, edge_rules = [], [], []
    for node in nodes.values():
        if node.kind == "dummy":
            continue
        anchors = [f"#{node.id}:target"] + ([f"#L{node.line}:target"] if node.line else [])
        scope = f"body:not(.cg-live):has({','.join(anchors)})"
        if node.line:
            node_rules.append(f"{scope} #{node.id} .cg-shape")
            line_rules.append(f"{scope} #L{node.line}")
        edge_rules.append(f"{scope} .e-{node.id}")
    for group, names in enumerate(program.inputs):
        scope = f"body:not(.cg-live):has({','.join(f'#n-{name}:target' for name in names)})"
        line_rules.append(f"{scope} #L{program.input_lines[group]}")
    rules = []
    if node_rules:
        rules.append(",\n".join(node_rules) + " { fill: color-mix(in srgb, var(--c) 24%, var(--panel)); "
                                              "stroke: var(--c); stroke-width: 2; }")
    rules.append(",\n".join(line_rules) + " { background: var(--accent-soft); box-shadow: inset 3px 0 var(--heading); }")
    rules.append(",\n".join(edge_rules) + " { stroke: var(--heading); stroke-width: 2; }")
    return "\n".join(rules)


def summary_svg(program, analysis, circuits, title):
    """A band summary of a large circuit: for each band of layers, the numbers of operations of each kind."""
    nodes, edges = build(program, circuits)
    bands = circuits.stage_of(program, analysis) if analysis.bilinear and len(program.inputs) == 2 else None
    rows = defaultdict(lambda: defaultdict(int))
    if bands:
        names = {"input": "Inputs", "encoding": "Linear forms", "product": "Products", "decoding": "Combinations"}
        order = ["Inputs", "Linear forms", "Products", "Combinations", "Outputs"]
        for node in nodes.values():
            band = "Outputs" if node.kind == "output" else names[bands[node.key][0]]
            rows[band][node.kind] += 1
    else:
        assign_layers(nodes, edges, None)
        depth = max((n.layer for n in nodes.values() if n.kind != "output"), default=0)
        size = max(1, -(-depth // 24))
        order = ["Inputs"]
        for node in nodes.values():
            if node.kind == "input":
                band = "Inputs"
            elif node.kind == "output":
                band = "Outputs"
            else:
                first = (node.layer - 1) // size * size + 1
                band = f"Steps {first}–{min(first + size - 1, depth)}" if size > 1 else f"Step {first}"
            rows[band][node.kind] += 1
            if band not in order and band != "Outputs":
                order.append(band)
        order.append("Outputs")
    order = [band for band in order if band in rows]
    widest = max(sum(rows[b].values()) for b in order)
    label_width, bar_width, row_height = 120, 520, 26
    parts = []
    for i, band in enumerate(order):
        y = MARGIN + i * row_height
        parts.append(f'<text class="cg-band-label" x="{label_width - 10}" y="{y + 9}">{escape(band)}</text>')
        x = label_width
        for kind in ("input", "scale", "add", "product", "output"):
            n = rows[band].get(kind, 0)
            if not n:
                continue
            w = max(2.0, bar_width * n / widest)
            parts.append(f'<g class="cg-node cg-{kind}"><rect class="cg-shape" x="{x:.1f}" y="{y}" width="{w:.1f}" '
                         f'height="18" rx="3"><title>{n} {KINDS[kind].lower()}{"s" if n != 1 else ""}</title></rect></g>')
            x += w
        parts.append(f'<text class="cg-band-count" x="{x + 8:.1f}" y="{y + 9}">{sum(rows[band].values())}</text>')
    width = label_width + bar_width + 60
    height = 2 * MARGIN + len(order) * row_height
    return (f'<svg class="cg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
            f'height="{height}" role="img" aria-labelledby="cg-title"><title id="cg-title">{escape(title)}</title>'
            f'{"".join(parts)}</svg>')


def key():
    """The key to the shapes, overlaid on the corner of the drawing, with swatches colored like the periodic table's."""
    samples = {
        "input": '<rect class="cg-shape" x="1" y="4" width="20" height="12" rx="4"/>',
        "add": '<circle class="cg-shape" cx="11" cy="10" r="7"/>',
        "product": '<rect class="cg-shape" x="4" y="3" width="14" height="14" rx="1.5"/>',
        "scale": '<polygon class="cg-shape" points="11,3 20,10 11,17 2,10"/>',
        "output": '<rect class="cg-shape" x="1" y="4" width="20" height="12" rx="1"/>',
    }
    labels = {"input": "Input", "add": "Addition", "product": "Product", "scale": "Constant factor", "output": "Output"}
    items = "".join(f'<li><svg class="cg-swatch cg-{kind}" viewBox="0 0 22 20" width="18" height="16" aria-hidden="true">'
                    f'{samples[kind]}</svg>{labels[kind]}</li>' for kind in samples)
    items += '<li><span class="cg-key-sign" aria-hidden="true">−</span>Subtracted</li>'
    return f'<div class="cg-key" aria-label="Key to the drawing"><ul>{items}</ul></div>'
