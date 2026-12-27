"""Quaternion multiplication cards and the importer for the kernels repository's two reports."""

import argparse
from html import escape
import json
import math
from pathlib import Path
import re

import yaml

from layout import ROOT, page

MAP = "quaternion-multiplication"
SNAPSHOT = ROOT / "content" / "measurements" / f"{MAP}.json"
PROFILE = dict(dtype="float64", batch=4096, backend="avx2", layout="rows")


def measurements(kernels, revision, timing, stability):
    """Select a common timing profile. The page compares against the compiled direct method."""
    if timing["map"] != MAP or stability["map"] != MAP or not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("Expected quaternion multiplication reports and a full kernels commit")
    for report in (timing, stability):
        if not report["scalar_agreement"] or report["commit"] not in ("local", revision):
            raise ValueError("Unexpected revision or failed scalar agreement")
    groups = [g for g in stability["groups"] if g["dtype"] == PROFILE["dtype"]]
    rows = {}
    for result in timing["results"]:
        if any(result[k] != v for k, v in PROFILE.items()):
            continue
        slug = result["implementation"]
        folder = kernels / "kernels" / MAP / slug
        manifest = yaml.safe_load((folder / "implementation.yml").read_text(encoding="utf-8"))
        method = stability["implementations"][slug]
        key = manifest["circuit"]
        kernel = manifest["variants"][PROFILE["backend"]]["kernel"]
        if (key in rows or manifest["map"] != "M000001" or
                not manifest["id"] == method["id"] == result["implementation_id"] or
                not kernel == result["kernel"] == method["kernels"][PROFILE["backend"]]):
            raise ValueError(f"Duplicate or inconsistent measurement for {slug}")
        # Use the compiled direct method too. The top-level 'direct' field is the NumPy baseline.
        backend = PROFILE["backend"]
        if backend not in method["backends"]:
            raise ValueError(f"Missing {backend} stability check for {slug}")
        label = slug + ("@fused" if method["fused_multiply_add"][backend] else "")
        # A group has a separate @fused entry only when fused and scalar outputs differ.
        errors = [g["methods"].get(label, g["methods"][slug])["relative"] for g in groups]
        maximum = max(e["max"] for e in errors if e["count"])
        ns = result["median_ns"]
        if not (0 < ns < math.inf and 0 <= maximum < math.inf):
            raise ValueError(f"Invalid measurement for {slug}")
        rows[key] = dict(slug=slug, implementation=manifest["id"], algorithm=manifest["algorithm"],
                         kernel=kernel, median_ns=ns, max_relative=maximum)
    expected = {p.parent.name for p in (kernels / "kernels" / MAP).glob("*/implementation.yml")}
    if {r["slug"] for r in rows.values()} != expected or "direct" not in expected:
        raise ValueError("Incomplete quaternion timing profile")
    # The directory offers other batch sizes only when the entire comparison is available.
    batches = {}
    for r in timing["results"]:
        if r["batch"] != PROFILE["batch"] and all(r[k] == v for k, v in PROFILE.items() if k != "batch"):
            values = batches.setdefault(str(r["batch"]), {})
            if r["kernel"] in values or not 0 < r["median_ns"] < math.inf:
                raise ValueError("Duplicate or invalid batch timing")
            values[r["kernel"]] = r["median_ns"]
    alternatives = {batch: {key: times[row["kernel"]] for key, row in sorted(rows.items())}
                    for batch, times in sorted(batches.items())
                    if all(row["kernel"] in times for row in rows.values())}
    return dict(kernels_revision=revision, profile=PROFILE, processor=timing["processor"],
                platform=timing["platform"], blocks=timing["blocks"], min_ms=timing["min_ms"],
                timing_digest=timing["output_sha256"], stability_digest=stability["digest"],
                seed=stability["seed"], samples=stability["samples"], cases=sum(g["cases"] for g in groups),
                circuits=dict(sorted(rows.items())), other_batches_ns=alternatives)


def ordered(snapshot):
    rows = snapshot["circuits"]
    direct, = [key for key, row in rows.items() if row["slug"] == "direct"]
    return sorted(rows, key=lambda key: (key != direct, rows[key]["median_ns"], key))


def glyph(products):
    """Small decorative layered graph, distinct from the full drawing on the circuit page."""
    middle = 4 if products in (12, 16) else 2 if products in (8, 11) else 3
    nodes = [[(x, 20 + (i - (n-1)/2) * (18 if n == 2 else 10)) for i in range(n)]
             for x, n in ((4, 3), (20, middle), (36, 3))]
    edges = "".join(f"M{x} {y}L{u} {v}" for a, b in zip(nodes, nodes[1:])
                    for x, y in a for u, v in b if abs(y-v) <= 15)
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="2.5" fill="{"currentColor" if x == 20 else "var(--panel)"}"/>'
                   for layer in nodes for x, y in layer)
    return (f'<svg class="qc-glyph" aria-hidden="true" viewBox="0 0 40 40" stroke="currentColor" stroke-width="1.5">'
            f'<path d="{edges}" opacity=".62"/>{dots}</svg>')


def card(record, counts, row, baseline, root):
    key, products = record["id"], counts["products"]
    # All eight records have an exact straight-line cost, including fixed scalings.
    operations, = [c["value"] for c in record["costs"] if c["model"] == {"id": "MOD000009", "version": 1}
                   and c["measure"] == {"id": "MEAS000006", "version": 1} and c["relation"] == "exact"]
    if record["algorithm"] != row["algorithm"] or operations != products + counts["additions"] + counts["scalings"]:
        raise ValueError(f"Check quaternion circuit {key} against the measurement snapshot")
    title = {"direct": "Direct multiplication", "howell-lafon-eight-products": "Howell–Lafon method"}.get(
        row["slug"], f"{products}-product method")
    ns = row["median_ns"]
    ratio = baseline / ns
    tone = "base" if row["slug"] == "direct" else "faster" if ratio > 1 else "slower"
    mantissa, exponent = f'{row["max_relative"]:.2e}'.split("e")
    power = str(int(exponent)).replace("-", "−")
    link = f'{root}circuits/{escape(record["slug"])}/'
    return f"""<article class="qc-card qc-{tone}">
<div class="qc-body"><div>
<h3>{glyph(products)}{escape(title)}</h3>
<div class="qc-tags"><span><small>Object</small> Quaternions</span><span><small>Map</small> Multiplication</span></div>
<div class="qc-tags"><span><small>In</small> ℍ × ℍ <code>(…, 4) × 2</code></span><span><small>Out</small> ℍ <code>(…, 4)</code></span></div>
</div><div class="qc-stats">
<div class="qc-primary"><span title="Straight-line operations including fixed scalings"><small>Operations</small>{operations}</span>
<span><small>Time / pair</small>{ns:.2f} <span class="qc-unit">ns</span></span>
<span><small>vs. direct</small>{ratio:.2f}×</span></div>
<div class="qc-secondary"><span><b>{products}</b> bilinear products</span>
<span title="Maximum observed relative Euclidean error">Max error&nbsp; <b>{mantissa} × 10<sup>{power}</sup></b></span></div>
</div></div>
<div class="qc-foot"><a href="{link}" aria-label="View {escape(title)}, circuit {key}">Circuit {key} <span aria-hidden="true">→</span></a>
<div class="qc-python" title="Proposed Python call with import opentanuki as ot"><code>z = <span>ot.algorithm.get</span>(<wbr><i>circuit</i>=<em>"{key}"</em>)(x, y)</code>
<button hidden type="button" aria-label="Copy Python for {key}" title="Copy proposed opentanuki call"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><rect x="8" y="8" width="13" height="13" rx="2"/><path d="M15 5V3H3V15H5"/></svg></button></div></div>
</article>"""


def program_page(record, program):
    """Keep detail links usable for release builds without the optional circuit-graph checkout."""
    name = escape(record["name"])
    body = f"""<article class="article">
<nav class="crumbs" aria-label="Breadcrumb"><a href="../../">Catalogue</a> ›
<a href="../../maps/{MAP}/#circuits">Quaternion multiplication</a> › {record['id']}</nav>
<h1>{name}</h1><p class="record-id">Circuit {record['id']} · Algorithm {record['algorithm']}</p>
<section><h2>Circuit program</h2><p>The two inputs and the output use the ordered basis (1, i, j, k).</p>
<pre class="table-scroll"><code>{escape(program)}</code></pre></section></article>"""
    return page(record["name"], body, None, False, root="../../../")


def section(database, documents, manifest, snapshot, root="../../"):
    """Use the circuit viewer's counts where available, otherwise use its database parser directly."""
    from frontier import database_module
    drawn = {item["id"]: item for item in manifest if item["map"] == "M000001"}
    keys = ordered(snapshot)
    baseline = snapshot["circuits"][keys[0]]["median_ns"]
    cards = []
    checker = None
    for key in keys:
        row = snapshot["circuits"][key]
        folder = database / "circuits" / f'{MAP}-{row["slug"]}'
        record = yaml.safe_load((folder / "circuit.yml").read_text(encoding="utf-8"))
        if record["id"] != key or record["slug"] != folder.name:
            raise ValueError(f"Expected {key} in {folder}")
        if key in drawn:
            counts = drawn[key]["counts"]
        else:
            checker = checker or database_module(database, "circuits")
            program = (folder / record["file"]).read_text(encoding="utf-8")
            analysis = checker.analyze(checker.parse(program))
            counts = dict(products=analysis.products, additions=analysis.additions_and_subtractions,
                          scalings=analysis.scalar_multiplications)
            documents[f"catalogue/circuits/{folder.name}/index.html"] = program_page(record, program)
        cards.append(card(record, counts, row, baseline, root))
    # Keep new and as yet unmeasured circuits accessible in the preview.
    others = "".join(f'<li><a href="{root}circuits/{escape(r["slug"])}/">{escape(r["name"])}</a></li>'
                     for key, r in drawn.items() if key not in keys)
    return ('<section id="circuits"><h2 id="algorithms">Algorithms and circuits</h2>'
            + "".join(cards) + (f'<ul class="map-list">{others}</ul>' if others else "")
            + '<span class="sr-only" role="status"></span></section>'
              '<script defer src="../../../assets/quaternion-cards.js"></script>')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import quaternion-multiplication timing and stability reports")
    parser.add_argument("kernels", type=Path)
    parser.add_argument("revision")
    parser.add_argument("timing", type=Path)
    parser.add_argument("stability", type=Path)
    args = parser.parse_args()
    data = measurements(args.kernels, args.revision, json.loads(args.timing.read_text()),
                        json.loads(args.stability.read_text()))
    SNAPSHOT.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
