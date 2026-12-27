"""Import native timing and stability reports and attach snapshots to catalogue records by ID."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import re

import yaml

from layout import ROOT

DIRECTORY = ROOT / "content" / "measurements"


def valid(value, *, positive=False):
    return type(value) in (float, int) and math.isfinite(value) and (value > 0 if positive else value >= 0)


def collect(kernels, revision, timing, stability, *, dtype="float64", backend="avx2",
            layout="rows", batch=None, direct=None):
    """Read one map and one comparable profile. Never use the report's scalar or NumPy baseline."""
    slug = timing["map"]
    if not re.fullmatch("[a-z0-9-]+", slug) or stability["map"] != slug or not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("Expected reports for the same map and a full kernels commit")
    for report in (timing, stability):
        if not report["scalar_agreement"] or report["commit"] not in ("local", revision):
            raise ValueError("Unexpected revision or failed scalar agreement")
    profile = dict(dtype=dtype, backend=backend, layout=layout)
    groups = [g for g in stability["groups"] if g["dtype"] == dtype]
    manifests = {p.parent.name: yaml.safe_load(p.read_text(encoding="utf-8"))
                 for p in (kernels / "kernels" / slug).glob("*/implementation.yml")}
    map_ids = {m["map"] for m in manifests.values()}
    if len(map_ids) != 1 or not groups:
        raise ValueError(f"Missing or inconsistent manifests or stability groups for {slug}")
    expected = {name for name, m in manifests.items() if backend in m["variants"]
                and (layout != "planar" or m.get("planar"))}
    rows, batches = {}, defaultdict(dict)
    for result in timing["results"]:
        if any(result[k] != v for k, v in profile.items()):
            continue
        name = result["implementation"]
        manifest = manifests[name]
        method = stability["implementations"][name]
        key = manifest["circuit"]
        kernel = manifest["variants"][backend]["kernel"]
        size, ns = result["batch"], result["median_ns"]
        if (manifest.get("placeholder_references") or backend not in method["backends"]
                or not manifest["id"] == method["id"] == result["implementation_id"]
                or not kernel == result["kernel"] == method["kernels"][backend]
                or type(size) is not int or size <= 0 or key in batches[size] or not valid(ns, positive=True)):
            raise ValueError(f"Invalid or duplicate timing for {slug}/{name} at batch {size}")
        batches[size][key] = ns
        if key in rows:
            if rows[key]["implementation"] != manifest["id"]:
                raise ValueError(f"Multiple implementations selected for {key}")
            continue
        # The stability tool reports a distinct fused result only where it differs from scalar.
        label = name + ("@fused" if method["fused_multiply_add"][backend] else "")
        errors = [g["methods"].get(label, g["methods"][name])["relative"] for g in groups]
        maxima = [e["max"] for e in errors if e["count"]]
        if not all(valid(value) for value in maxima):
            raise ValueError(f"Invalid stability data for {slug}/{name}")
        rows[key] = dict(slug=name, implementation=manifest["id"], algorithm=manifest["algorithm"],
                         kernel=kernel, max_relative=max(maxima, default=None))
    complete = {n: values for n, values in batches.items() if values.keys() == rows.keys()}
    if not complete or {r["slug"] for r in rows.values()} != expected:
        raise ValueError(f"Incomplete timing profile for {slug}")
    if batch is None:
        batch = max(complete)
    if batch not in complete:
        raise ValueError(f"No complete batch {batch} for {slug}")
    for key, ns in complete.pop(batch).items():
        rows[key]["median_ns"] = ns
    baseline = next((k for k, r in rows.items() if r["slug"] == (direct or "direct")), None)
    if direct and baseline is None:
        raise ValueError(f"No timing for direct implementation {direct}")
    return dict(map=map_ids.pop(), slug=slug, direct=baseline, kernels_revision=revision,
                profile=dict(profile, batch=batch), processor=timing["processor"], platform=timing["platform"],
                blocks=timing["blocks"], min_ms=timing["min_ms"], timing_digest=timing["output_sha256"],
                stability_digest=stability["digest"], seed=stability["seed"], samples=stability["samples"],
                cases=sum(g["cases"] for g in groups), circuits=dict(sorted(rows.items())),
                other_batches_ns={str(n): dict(sorted(v.items())) for n, v in sorted(complete.items())})


def load(maps, directory=DIRECTORY):
    """Discover snapshots by map ID. Data for maps outside a partial build is ignored."""
    slugs = {m["id"]: m["slug"] for m in maps}
    snapshots = {}
    for path in sorted(directory.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        key = data["map"]
        if key not in slugs:
            continue
        if key in snapshots or data["slug"] != slugs[key]:
            raise ValueError(f"Duplicate or mismatched measurements for {key} in {path}")
        snapshots[key] = data
    return snapshots


def attach(rows, maps, snapshots):
    """Bind a timing only to its map, circuit and algorithm. Missing coverage leaves an unmeasured card."""
    indexed = {r["id"]: r for r in rows}
    for map_id, data in snapshots.items():
        records = data["circuits"]
        baseline = data["direct"]
        default = str(data["profile"]["batch"])
        batches = data.get("other_batches_ns", {})
        if (not records or (baseline is not None and baseline not in records) or default in batches
                or any(values.keys() != records.keys() for values in batches.values())
                or not re.fullmatch("[a-f0-9]{40}", data["kernels_revision"])):
            raise ValueError(f"Invalid measurement profile for {map_id}")
        for key, measurement in records.items():
            row = indexed.get(key)
            times = {default: measurement["median_ns"], **{n: v[key] for n, v in batches.items()}}
            error = measurement["max_relative"]
            if (not row or "ops" not in row or row["mapId"] != map_id
                    or row["algorithm"] != measurement["algorithm"]
                    or not all(n.isdecimal() and int(n) > 0 and valid(t, positive=True) for n, t in times.items())
                    or (error is not None and not valid(error))):
                raise ValueError(f"Invalid measurement or catalogue mismatch for {map_id}/{key}")
            row.update(times=times, implementation=measurement["implementation"], python=True)
            if baseline:
                row["direct"] = key == baseline
            if error is not None:
                row["error"] = error
        maps[map_id]["benchmark"] = {k: data[k] for k in ("profile", "processor", "cases", "kernels_revision", "direct")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kernels", type=Path)
    parser.add_argument("revision")
    parser.add_argument("timing", type=Path)
    parser.add_argument("stability", type=Path)
    parser.add_argument("--backend", default="avx2")
    parser.add_argument("--dtype", default="float64")
    parser.add_argument("--layout", default="rows")
    parser.add_argument("--batch", type=int, help="Default batch size (largest complete batch if omitted)")
    parser.add_argument("--direct", help="Implementation slug of the direct method if different from direct")
    parser.add_argument("--output-dir", type=Path, default=DIRECTORY)
    args = parser.parse_args()
    snapshot = collect(args.kernels, args.revision, json.loads(args.timing.read_text(encoding="utf-8")),
                       json.loads(args.stability.read_text(encoding="utf-8")), backend=args.backend,
                       dtype=args.dtype, layout=args.layout, batch=args.batch, direct=args.direct)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / (snapshot["slug"] + ".json")).write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
