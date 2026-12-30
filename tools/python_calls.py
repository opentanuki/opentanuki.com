"""Find the selectors supported by the default float64 call in a local API publication."""

from base64 import b64decode
from collections import defaultdict
from datetime import datetime, timezone
import json
import re


def payload(path):
    """Read metadata from the publisher's local tree. The Python client verifies signatures at binding time."""
    if not path.is_file():
        return {}
    envelope = json.loads(path.read_bytes())
    if not (envelope.get("signature") or envelope.get("signatures")):
        return {}
    return json.loads(b64decode(envelope["payload"], validate=True))


def current(doc):
    expires = doc.get("expires")
    return expires and datetime.fromisoformat(expires.replace("Z", "+00:00")) > datetime.now(timezone.utc)


def default_ranking(folder, mid, candidates):
    board = payload(folder / "leaders.signed.json")
    if (not current(board) or candidates["map"] != mid or
            any(board.get(k) != candidates[k] for k in ("map", "revision", "selection_id"))):
        return {}
    target = dict(instance=mid, dtype="float64", layout="row-major", metric="relative-l2", normalization="l2")
    profiles = [entry for entry in board.get("stability", {}).values()
                if all(entry["profile"].get(k) == v for k, v in target.items())]
    return profiles[0] if len(profiles) == 1 else {}


def eligible(api, map_ids, bindings):
    """Index both selectors, keeping the circuit and implementation of each ranked build together."""
    found = defaultdict(set)
    if api is None:
        return found
    manifest = payload(api / "manifest.signed.json")
    if not current(manifest):
        return found
    revoked = set(manifest["revocations"]["artifacts"])
    active = {(i["id"], i["algorithm"], i.get("circuit")) for group in bindings.values() for i in group}
    exports = {}
    backends = {"scalar": [], "sse2": ["sse2"], "avx2": ["avx2", "fma"],
                "avx512": ["avx2", "avx512f"], "neon": ["neon"]}

    def available(artifact, kernel, impl, mid):
        sha = artifact["sha256"]
        if (sorted(kernel["requires"]) != backends.get(kernel["backend"])
                or (kernel["backend"] != "scalar" and artifact["architecture"] !=
                    ("aarch64" if kernel["backend"] == "neon" else "x86_64"))
                or "runtime" in artifact or sha in revoked or not re.fullmatch("[a-f0-9]{64}", sha)
                or artifact["os"] != "linux"
                or artifact["abi_version"] != 3 or "float64" not in artifact["data_types"]
                or "row-major" not in artifact["layouts"] or artifact.get("libc", "glibc") != "glibc"
                or kernel["architecture"] not in ("generic", artifact["architecture"])):
            return False
        if sha not in exports:
            desc = payload(api / "artifacts" / f"{sha}.json")
            exports[sha] = set()
            if (desc.get("sha256") == sha and desc["format"] == "so" and desc["os"] == "linux"
                    and desc["abi_version"] == 3 and desc.get("libc", "glibc") == "glibc"):
                exports[sha] = {(desc["architecture"], e["map"], e["algorithm"], e["circuit"],
                                 e["implementation"], e["kernel"], tuple(e["requires"]))
                                for e in desc["exports"] if e["layout"] == "row-major" and e["dtype"] == "float64"}
        return (artifact["architecture"], mid, impl["algorithm"], impl["circuit"], impl["id"],
                kernel["id"], tuple(kernel["requires"])) in exports[sha]

    for mid in map_ids:
        folder = api / "maps" / mid
        if not (folder / "kernels.json").is_file() or not (folder / "leaders.signed.json").is_file():
            continue
        doc = json.loads((folder / "kernels.json").read_bytes())
        entry = default_ranking(folder, mid, doc)
        if not entry:
            continue
        ranked = {e["kernel"]: e for e in entry["ranking"] if e["samples"] > 0 and not e.get("undefined")}
        for impl in doc["implementations"]:
            if (impl["id"], impl["algorithm"], impl["circuit"]) not in active:
                continue
            if (impl["instance"] != mid or impl["parameters"] or impl["domain"] not in (None, "D000001")
                    or impl["conditions"] not in ({}, {"assumptions": []}) or not impl["batched"]
                    or "float64" not in impl["data_types"] or "row-major" not in impl["layouts"]
                    or any(impl[f] != entry["profile"][f] for f in
                           ("domain", "basis", "input_dimensions", "output_dimension", "conditions"))):
                continue
            for kernel in impl["kernels"]:
                pick = ranked.get(kernel["id"])
                if (not pick or pick["implementation"] != impl["id"] or pick["backend"] != kernel["backend"]
                        or pick["algorithm"] != impl["algorithm"] or pick["circuit"] != impl["circuit"]
                        or pick.get("fused_multiply_add", kernel["fused_multiply_add"]) != kernel["fused_multiply_add"]):
                    continue
                if any(available(a, kernel, impl, mid) for a in kernel["artifacts"]):
                    for selector in (impl["algorithm"], impl["circuit"]):
                        found[mid, impl["algorithm"], selector].add(impl["id"])
                    break
    return found
