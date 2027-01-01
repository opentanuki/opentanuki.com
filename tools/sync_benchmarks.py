"""Consume compact, verified reference reports from the private kernels workflow."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import shutil
from zipfile import ZipFile

import leaders
import measurements

REPO = "opentanuki/kernels"
WORKFLOW = "benchmarks.yml"
TARGET = "linux-x86_64"
EVENTS = {"push", "schedule", "workflow_dispatch"}


def github(path):
    return subprocess.check_output(["gh", "api", f"repos/{REPO}/actions/{path}"], timeout=90)


def pages(request, route, key):
    for n in range(1, 101):
        join = "&" if "?" in route else "?"
        rows = json.loads(request(f"{route}{join}per_page=100&page={n}"))[key]
        yield from rows
        if len(rows) < 100:
            return
    raise RuntimeError("Too many pages in the requested interval")


def reports(archive, head, shard):
    """Never extract archives, run kernels code, or load raw test corpora."""
    with ZipFile(BytesIO(archive)) as z:
        size = 0
        for item in z.infolist():
            if not re.fullmatch(rf"website-{shard}-[a-z0-9-]+\.json", item.filename):
                continue
            size += item.file_size
            if size > 64 * 1024 * 1024:
                raise ValueError("Oversize reference report")
            doc = json.loads(z.read(item))
            if (doc["format"] != 1 or doc["target"] != TARGET or doc["shard"] != shard
                    or doc["head"] != head or type(doc["population"]) is not int
                    or not 0 < len(doc["manifests"]) <= doc["population"]):
                raise ValueError("Invalid reference report")
            timing, stability = doc["timing"], doc["stability"]
            if (timing["commit"] != head or stability["commit"] != head
                    or timing["blocks"] != 12 or timing["min_ms"] != 10 or stability["samples"] != 512
                    or not stability["groups"] or not timing["processor"]):
                raise ValueError("Unexpected revision or smoke benchmark")
            for slug, m in doc["manifests"].items():
                if (not re.fullmatch("[a-z0-9-]+", slug) or not re.fullmatch("M[0-9]+", m["map"])
                        or not re.fullmatch("A[0-9]+", m["algorithm"]) or not re.fullmatch("I[0-9]+", m["id"])
                        or not re.fullmatch("K[0-9]+", m["variants"]["avx2"]["kernel"])
                        or not all(type(i) is int and i > 0 for i in [*m["input_dimensions"], m["output_dimension"]])):
                    raise ValueError("Unregistered reference measurement")
            data = measurements.collect(None, head, timing, stability, manifests=doc["manifests"], batch=4096)
            yield data, doc["population"]


def apply(directory, data, population, source):
    """Apply one kernel folder's report to its own profile. Folders of the same map never share one."""
    folder = leaders.folder_of(directory, data)
    pending = leaders.folder_of(directory / "pending", data)
    path = folder / "profile.json"
    if path.exists():
        state = leaders.read_json(path)
        if source <= state.get("source", []):
            return False
        if leaders.profile(state) != leaders.profile(data):
            # Collect incompatible shards separately. A partial set cannot displace live scores.
            if len(data["circuits"]) == population:
                leaders.save(directory, data, replace=True)
                leaders.write_json(path, dict(leaders.read_json(path), source=source))
            else:
                encoded = json.dumps(leaders.profile(data), sort_keys=True).encode()
                root = pending / sha256(encoded).hexdigest()
                staged = leaders.folder_of(root, data)
                counter = root / "count.json"
                n = leaders.read_json(counter) if counter.exists() else 0
                n += sum(not (staged / (key + ".json")).exists() for key in data["circuits"])
                leaders.update(root, data, source=source)
                leaders.write_json(counter, n)
                if n != population:
                    print(f"::warning::Staged {n}/{population} results for {data['map']}/{data['slug']} on another profile")
                    return False
                backup = root / "previous"
                folder.rename(backup)
                try:
                    staged.rename(folder)
                except OSError:
                    backup.rename(folder)
                    raise
            shutil.rmtree(pending, ignore_errors=True)
            return True
    changed = leaders.update(directory, data, source=source)
    if changed:
        # An older, incomplete replacement must not supersede a fresh live result.
        shutil.rmtree(pending, ignore_errors=True)
    return changed


def consume(run, directory, request):
    if (run["event"] not in EVENTS or run["head_branch"] != "main" or run["status"] != "completed"
            or run["path"] != ".github/workflows/" + WORKFLOW
            or (run.get("head_repository") or {}).get("full_name") != REPO):
        return set()
    head = run["head_sha"]
    if not re.fullmatch("[a-f0-9]{40}", head):
        raise ValueError("Invalid source commit")
    selected = []
    for item in pages(request, f'runs/{int(run["id"])}/artifacts', "artifacts"):
        match = re.fullmatch(r"measure-results-linux-x86_64-(\d+)", item["name"])
        if match:
            if item["expired"] or item["size_in_bytes"] > 32 * 1024 * 1024:
                raise ValueError(f'Unavailable reference artifact {item["id"]}')
            selected.append((int(match[1]), int(item["id"])))
    changed = set()
    for shard, artifact in sorted(selected):
        archive = request(f"artifacts/{artifact}/zip")
        for data, population in reports(archive, head, shard):
            if apply(directory, data, population, [run["run_number"], run["run_attempt"], shard]):
                changed.add(f'{data["map"]}/{data["slug"]}')
    return changed


def sync(directory, request=github, *, limit=12):
    """Drain completed runs in order. Leave in-flight runs and retries for a later pass."""
    marker = directory / "cursor.json"
    previous = leaders.read_json(marker) if marker.exists() else {"number": 0, "attempts": {}}
    cursor = previous["number"]
    attempts = dict(previous["attempts"])
    todo = []
    for run in pages(request, f"workflows/{WORKFLOW}/runs?branch=main", "workflow_runs"):
        n = run["run_number"]
        if n <= cursor - 32:
            break
        if n > cursor or run["run_attempt"] > attempts.get(str(n), 1):
            todo.append(run)
    changed = set()
    for run in sorted(todo, key=lambda r: r["run_number"])[:limit]:
        if run["status"] != "completed":
            break
        changed.update(consume(run, directory, request))
        cursor = max(cursor, run["run_number"])
        attempts[str(run["run_number"])] = run["run_attempt"]
    current = dict(number=cursor, attempts={k: v for k, v in attempts.items() if int(k) > cursor - 32})
    if current != previous:
        directory.mkdir(parents=True, exist_ok=True)
        leaders.write_json(marker, current)
    return sorted(changed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=measurements.DIRECTORY)
    args = parser.parse_args()
    print("Updated profiles", sync(args.output_dir))
