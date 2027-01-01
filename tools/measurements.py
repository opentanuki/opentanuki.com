"""Import native timing and stability reports and attach snapshots to catalogue records by ID."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import re

import yaml

import incremental
import leaders
from layout import ROOT

DIRECTORY = ROOT / "content" / "measurements"


def valid(value, *, positive=False):
    return type(value) in (float, int) and math.isfinite(value) and (value > 0 if positive else value >= 0)


def collect(kernels, revision, timing, stability, *, dtype="float64", backend="avx2",
            layout="rows", batch=None, direct=None, candidate=None, manifests=None):
    """Read one map and one comparable profile. Never use the report's scalar or NumPy baseline."""
    slug = timing["map"]
    if not re.fullmatch("[a-z0-9-]+", slug) or stability["map"] != slug or not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("Expected reports for the same map and a full kernels commit")
    for report in (timing, stability):
        if not report["scalar_agreement"] or report["commit"] not in ("local", revision):
            raise ValueError("Unexpected revision or failed scalar agreement")
    profile = dict(dtype=dtype, backend=backend, layout=layout)
    groups = [g for g in stability["groups"] if g["dtype"] == dtype]
    if manifests is None:
        base = kernels / "kernels" / slug
        if candidate is not None and not re.fullmatch("[a-z0-9-]+", candidate):
            raise ValueError("Expected the implementation directory name")
        paths = [base / candidate / "implementation.yml"] if candidate else base.glob("*/implementation.yml")
        manifests = {p.parent.name: incremental.read_yaml(p) for p in paths}
    map_ids = {m["map"] for m in manifests.values()}
    if len(map_ids) != 1 or not groups:
        raise ValueError(f"Missing or inconsistent manifests or stability groups for {slug}")
    expected = {name for name, m in manifests.items() if backend in m["variants"]
                and (layout != "planar" or m.get("planar"))}
    rows, batches = {}, defaultdict(dict)
    for result in timing["results"]:
        if candidate and result["implementation"] != candidate:
            continue
        if any(result[k] != v for k, v in profile.items()):
            continue
        name = result["implementation"]
        manifest = manifests[name]
        method = stability["implementations"][name]
        key = manifest.get("circuit") or manifest["algorithm"]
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
    shapes = {(tuple(m.get("input_dimensions", ())), m.get("output_dimension"))
              for name, m in manifests.items() if name in expected}
    if len(shapes) != 1:
        raise ValueError("Cannot award one map badge across different input and output dimensions")
    inputs, output = shapes.pop()
    protocol = dict(inputs=list(inputs), output=output,
                    timing={k: timing.get(k) for k in ("schema", "compiler", "build_type", "machine", "warmup", "seed")},
                    stability=stability.get("schema"),
                    groups=[[g.get("family"), g["cases"], g.get("zero_products")] for g in groups])
    return dict(protocol=protocol, leaders=leaders.seed(rows), map=map_ids.pop(), slug=slug, direct=baseline, kernels_revision=revision,
                profile=dict(profile, batch=batch), processor=timing["processor"], platform=timing["platform"],
                blocks=timing["blocks"], min_ms=timing["min_ms"], timing_digest=timing["output_sha256"],
                stability_digest=stability["digest"], seed=stability["seed"], samples=stability["samples"],
                cases=sum(g["cases"] for g in groups), circuits=dict(sorted(rows.items())),
                other_batches_ns={str(n): dict(sorted(v.items())) for n, v in sorted(complete.items())})


def load(maps, directory=DIRECTORY):
    """Discover one snapshot per measured kernel folder, keyed "<map ID>/<kernel folder>". Data for maps outside a
    partial build is ignored."""
    snapshots = {}
    for key in sorted(m["id"] for m in maps):
        folder = directory / key
        if (folder / "profile.json").is_file():
            raise ValueError(f"{folder} holds one profile for the whole map; profiles belong in <map ID>/<kernel folder>/")
        if not folder.is_dir():
            continue
        for sub in sorted(folder.iterdir()):
            if (sub / "profile.json").is_file():
                data = leaders.load(sub)
                if data["map"] != key or data["slug"] != sub.name:
                    raise ValueError(f"Map ID or kernel folder mismatch in {sub}")
                snapshots[f"{key}/{sub.name}"] = data
    return snapshots


def attach(rows, maps, snapshots, sources=None):
    """Bind a timing only to its map, circuit and algorithm, and each profile's leaders only to the cards it
    measured. Missing coverage leaves an unmeasured card. Given the source path of each implementation, a timing
    must also come from the kernel folder named by its profile."""
    indexed = {r["id"]: r for r in rows}
    for key, data in snapshots.items():
        map_id, records = data["map"], data["circuits"]
        baseline = data["direct"]
        default = str(data["profile"]["batch"])
        batches = data.get("other_batches_ns", {})
        if (not records or (baseline is not None and baseline not in records) or default in batches
                or any(not values.keys() <= records.keys() for values in batches.values())
                or not re.fullmatch("[a-f0-9]{40}", data["kernels_revision"])):
            raise ValueError(f"Invalid measurement profile for {key}")
        domains = set()
        for record, measurement in records.items():
            row = indexed.get(record)
            times = {default: measurement["median_ns"], **{n: v[record] for n, v in batches.items() if record in v}}
            error = measurement["max_relative"]
            revision = measurement.get("kernels_revision", data["kernels_revision"])
            source = f'kernels/{data["slug"]}/'
            if (not row or row["mapId"] != map_id or not re.fullmatch("[a-f0-9]{40}", revision)
                    or row["algorithm"] != measurement["algorithm"] or "profile" in row
                    or (sources is not None and not sources.get(measurement["implementation"], "").startswith(source))
                    or not all(n.isdecimal() and int(n) > 0 and valid(t, positive=True) for n, t in times.items())
                    or (error is not None and not valid(error))):
                raise ValueError(f"Invalid measurement or catalogue mismatch for {key}/{record}")
            if "ops" not in row:
                protocol = data["protocol"]
                if not protocol["inputs"] or not protocol["output"]:
                    raise ValueError(f"Missing benchmark dimensions for {record}")
                row.update(inputs=protocol["inputs"], output=protocol["output"])
            row.update(times=times, implementation=measurement["implementation"], revision=revision, profile=key)
            if baseline:
                row["direct"] = record == baseline
            if error is not None:
                row["error"] = error
            domains.add(row.get("domain"))
        report = {k: data[k] for k in ("profile", "processor", "cases", "kernels_revision", "direct", "leaders")}
        # a profile whose circuits all assume the same restricted input domain says so beside its leaders
        if len(domains) == 1 and None not in domains:
            report["domain"] = domains.pop()
        maps[map_id].setdefault("benchmarks", {})[key] = report


def keep_used_benchmarks(rows, maps):
    """After rows move to the pages of their instances, give each page only the profiles of its own rows."""
    used = defaultdict(set)
    for row in rows:
        if row.get("profile"):
            used[row["mapId"]].add(row["profile"])
    for key, m in maps.items():
        reports = m.pop("benchmarks", {})
        kept = {p: reports[p] for p in sorted(used[key]) if p in reports}
        if kept:
            m["benchmarks"] = kept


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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--candidate", help="Import only this new implementation and compare it with the incumbents")
    mode.add_argument("--replace-map", action="store_true",
                      help="Explicitly remeasure and replace the complete profile of one kernel folder")
    args = parser.parse_args()
    timing = json.loads(args.timing.read_text(encoding="utf-8"))
    if not args.replace_map and not args.candidate:
        names = {r["implementation"] for r in timing["results"]}
        if len(names) != 1:
            parser.error("Select one --candidate SLUG, or use --replace-map to initialize or refresh an entire map")
        args.candidate = names.pop()
    snapshot = collect(args.kernels, args.revision, timing,
                       json.loads(args.stability.read_text(encoding="utf-8")), backend=args.backend,
                       dtype=args.dtype, layout=args.layout, batch=args.batch, direct=args.direct,
                       candidate=args.candidate)
    print(leaders.save(args.output_dir, snapshot, replace=args.replace_map))
