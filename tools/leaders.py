"""Persist two record IDs per map. A submission touches only that map and its two incumbents."""

from contextlib import contextmanager
import json
import math
from pathlib import Path
import re
from tempfile import TemporaryDirectory

METRICS = {"fastest": "median_ns", "most_accurate": "max_relative"}
PROVENANCE = ("kernels_revision", "timing_digest", "stability_digest")


def validate(key, row):
    if not re.fullmatch(r"[CA]\d+", key):
        raise ValueError(f"Invalid candidate ID {key}")
    for field in METRICS.values():
        value = row[field]
        if value is None and field == "max_relative":
            continue
        if type(value) not in (float, int) or not math.isfinite(value) or value < 0 or (field == "median_ns" and value == 0):
            raise ValueError(f"Invalid {field} for {key}")


def challenge(winners, key, row, read):
    """Compare only the two scalar scores. Strict improvement keeps the incumbent on ties."""
    validate(key, row)
    new = dict(winners)
    cache = {}
    for badge, field in METRICS.items():
        value = row[field]
        if value is None:
            continue
        old = winners.get(badge)
        if old is not None and old not in cache:
            cache[old] = read(old)
        if old is None or value < cache[old][field]:
            new[badge] = key
    return new


def seed(records):
    """One-time initialization for a new profile or an explicit full remeasurement."""
    winners = {}
    for key in sorted(records):
        winners = challenge(winners, key, records[key], records.__getitem__)
    return winners


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def entry(data, key):
    return dict(data["circuits"][key], **{k: data[k] for k in PROVENANCE},
                batches={n: times[key] for n, times in data["other_batches_ns"].items()})


def profile(data):
    return {k: v for k, v in data.items() if k not in ("circuits", "other_batches_ns", "leaders", "direct", *PROVENANCE)}


@contextmanager
def locked(folder):
    """Serialize local writers to one map, including two candidates racing the same incumbent."""
    lock = folder.with_suffix(".lock")
    try:
        lock.mkdir(parents=True)
    except FileExistsError:
        raise RuntimeError(f"Measurement update already in progress for {folder.name}") from None
    try:
        yield
    finally:
        lock.rmdir()


def submit(folder, data):
    """Append a measured candidate. No directory listing, catalogue access, or sort of existing records."""
    key, = data["circuits"]
    candidate = entry(data, key)
    validate(key, candidate)
    state = read_json(folder / "profile.json")
    if profile(state) != profile(data):
        raise ValueError("Incompatible workload or benchmark profile. Use a comparable run or refresh the map.")
    target = folder / (key + ".json")
    if target.exists() and read_json(target) != candidate:
        raise ValueError("An existing measurement changed. Refresh this map to handle possible leader regression.")

    def read(old):
        if not re.fullmatch(r"[CA]\d+", old):
            raise ValueError("Invalid incumbent ID")
        return read_json(folder / (old + ".json"))

    winners = challenge(state["leaders"], key, candidate, read)
    if data["direct"] and state["direct"] not in (None, key):
        raise ValueError("The map already has a direct baseline")
    updated = dict(state, leaders=winners, direct=state["direct"] or data["direct"])
    if not target.exists():
        write_json(target, candidate)
    if updated != state:
        write_json(folder / "profile.json", updated)
    return winners


def save(directory, data, *, replace=False):
    """Initialize a map or append one result. Replacing existing measurements must be explicit."""
    if not re.fullmatch(r"M\d+", data["map"]):
        raise ValueError("Invalid map ID")
    folder = directory / data["map"]
    with locked(folder):
        if folder.exists() and not replace:
            if len(data["circuits"]) != 1:
                raise ValueError("Use --candidate for a submission or --replace-map for a full remeasurement")
            return submit(folder, data)
        winners = data["leaders"]
        with TemporaryDirectory(dir=directory) as tmp:
            staged, backup = Path(tmp) / "new", Path(tmp) / "old"
            staged.mkdir()
            for key in data["circuits"]:
                validate(key, data["circuits"][key])
                write_json(staged / (key + ".json"), entry(data, key))
            write_json(staged / "profile.json", dict(profile(data), direct=data["direct"], leaders=winners))
            if folder.exists():
                folder.rename(backup)
            try:
                staged.rename(folder)
            except OSError:
                if backup.exists():
                    backup.rename(folder)
                raise
        return winners


def load(folder):
    """Materialize display data for a full static build. Winners are already known."""
    data = read_json(folder / "profile.json")
    rows, batches = {}, {}
    for path in sorted(folder.glob("[CA]*.json")):
        row = read_json(path)
        for n, value in row.pop("batches").items():
            batches.setdefault(n, {})[path.stem] = value
        rows[path.stem] = row
    for badge, key in data["leaders"].items():
        if key not in rows or rows[key][METRICS[badge]] is None:
            raise ValueError(f"Invalid {badge} for {folder.name}")
    if "fastest" not in data["leaders"]:
        raise ValueError(f"Missing fastest record for {folder.name}")
    primary = rows[data["leaders"]["fastest"]]
    return dict(data, circuits=rows, other_batches_ns=batches, **{k: primary[k] for k in PROVENANCE})
