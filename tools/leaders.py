"""Persist two record IDs per measured kernel folder. A submission touches only that folder and its two incumbents.

A map can have several kernel folders, one for each instance whose parameters are fixed and one for each restricted
input domain, so measurements live in <map ID>/<kernel folder>/ and each folder has its own leaders."""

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
    return {k: v for k, v in data.items() if k not in ("circuits", "other_batches_ns", "leaders", "direct", "source", *PROVENANCE)}


def folder_of(directory, data):
    """The folder of one profile: its map ID, then the kernel folder that was measured."""
    if not re.fullmatch(r"M\d+", data["map"]) or not re.fullmatch("[a-z0-9-]+", data["slug"]):
        raise ValueError("Invalid map ID or kernel folder")
    return directory / data["map"] / data["slug"]


@contextmanager
def locked(folder):
    """Serialize local writers to one profile, including two candidates racing the same incumbent."""
    lock = folder.with_suffix(".lock")
    try:
        lock.mkdir(parents=True)
    except FileExistsError:
        raise RuntimeError(f"Measurement update already in progress for {folder.name}") from None
    try:
        yield
    finally:
        lock.rmdir()


def save(directory, data, *, replace=False):
    """Initialize a profile or append one result. Replacing existing measurements must be explicit."""
    folder = folder_of(directory, data)
    with locked(folder):
        if folder.exists() and not replace:
            if len(data["circuits"]) != 1:
                raise ValueError("Use --candidate for a submission or --replace-map for a full remeasurement")
            return _update(folder, data)[0]
        winners = data["leaders"]
        with TemporaryDirectory(dir=folder.parent) as tmp:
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


def update(directory, data, *, source=None):
    """Apply a measured batch to one profile. Repair at most once when a winning score regresses."""
    if not data["circuits"]:
        raise ValueError("Empty update")
    folder = folder_of(directory, data)
    with locked(folder):
        return _update(folder, data, source)[1]


def _update(folder, data, source=None):
    path = folder / "profile.json"
    state = read_json(path) if path.exists() else dict(profile(data), direct=None, leaders={})
    if profile(state) != profile(data):
        raise ValueError("Incompatible benchmark profile")
    if source and source <= state.get("source", []):
        return state["leaders"], False
    winners = state["leaders"]
    cache, changed = {}, {}

    def read(key):
        if not re.fullmatch(r"[CA]\d+", key):
            raise ValueError("Invalid incumbent")
        if key not in cache:
            cache[key] = read_json(folder / (key + ".json"))
        return cache[key]

    repair = set()
    for key in data["circuits"]:
        candidate = entry(data, key)
        validate(key, candidate)
        if (folder / (key + ".json")).exists():
            previous = read(key)
            if previous["implementation"] != candidate["implementation"]:
                raise ValueError(f"Conflicting implementation for {key}")
            if previous == candidate:
                continue
            for badge, field in METRICS.items():
                if winners.get(badge) == key and (
                        candidate[field] is None or candidate[field] > previous[field]):
                    repair.add(badge)
        cache[key] = changed[key] = candidate
        winners = challenge({k: v for k, v in winners.items() if k not in repair}, key, candidate, read)
    if repair:
        # Only a displaced incumbent requires examining other candidates for this profile.
        keys = {p.stem for p in folder.glob("[CA]*.json")} | changed.keys()
        for badge in repair:
            field = METRICS[badge]
            old = state["leaders"][badge]
            winners.pop(badge, None)
            best = min(((read(k)[field], k != old, k) for k in keys if read(k)[field] is not None),
                       default=None)
            if best:
                winners[badge] = best[2]
    if data["direct"] and state["direct"] not in (None, data["direct"]):
        raise ValueError("Conflicting direct implementations")
    updated = dict(state, leaders=winners, direct=state["direct"] or data["direct"])
    if source:
        updated["source"] = source
    folder.mkdir(parents=True, exist_ok=True)
    for key, row in changed.items():
        write_json(folder / (key + ".json"), row)
    if updated != state or not path.exists():
        write_json(path, updated)
    return winners, bool(changed) or updated != state
