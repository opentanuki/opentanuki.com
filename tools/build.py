#!/usr/bin/env python3
"""Build the Open TANUKI catalogue pages from the database records."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import gzip
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

import yaml

from layout import SLOGAN, STATUSES, dot, page, preview_mark, status_bar
import algorithms
import circuit_pages
import measurements
import results
import figures
import incremental
import frontier
import pages
import resources

ROOT = Path(__file__).resolve().parents[1]
VERIFICATION = {"lean": "Lean-verified", "sat": "SAT-certified", "literature": "Published", "written": "Written proof"}


def read_yaml(path):
    return incremental.read_yaml(path)


def versioned(database, kind):
    """Every version of every model or measure, keyed by identifier and version."""
    return {(r["id"], r["version"]): r for r in map(read_yaml, sorted((database / f"{kind}s").glob("*/v*.yml")))}


def graph_links(graphs):
    """For each catalogue record that a proof graph supports, the graph's slug and the first node naming it."""
    links = {}
    for directory in sorted((graphs / "graphs").glob("*/")) if graphs.is_dir() else []:
        manifest = directory / "manifest.json"
        if not manifest.is_file():
            continue
        for node in json.loads(manifest.read_text(encoding="utf-8"))["nodes"]:
            for key in node.get("catalogue", []):
                links.setdefault(key, (directory.name, node["id"]))
    return links


def property_graph_links(graphs):
    """For each object that a property graph covers, the graph's slug (graphs named *-properties)."""
    links = {}
    for directory in sorted((graphs / "graphs").glob("*-properties/")) if graphs.is_dir() else []:
        manifest = directory / "manifest.json"
        if manifest.is_file():
            for node in json.loads(manifest.read_text(encoding="utf-8"))["nodes"]:
                for key in node.get("catalogue", []):
                    links.setdefault(key, directory.name)
    return links


def records(database, kind, with_paths=False):
    """Records of one type, stored as id.yml or slug.yml, or as kind.yml in a directory at any depth."""
    directory = database / ("families" if kind == "family" else f"{kind}s")
    if not directory.is_dir():
        return []
    paths = sorted(directory.glob("*.yml")) + sorted(directory.rglob(f"*/{kind}.yml"))
    return [(read_yaml(path), path) for path in paths] if with_paths else [read_yaml(path) for path in paths]


# a census with more rows than this is split into chunks for the lookup on its family page
CHUNK_ROWS = 1000


def census_code_value(census, dimension, code):
    """The integer value of a census code, as in the database's tools/census.py."""
    if dimension == 3:
        return int(code, 16)
    return sum(int(digit) * census["field"] ** s for s, digit in enumerate(code))


def publish_census(family, path, out):
    """Copy a family's census files to its page and write the data its lookup reads.

    Returns, for each census, the class count, the law count, and the numbers of classes by tensor rank
    and border rank."""
    folder = out / "families" / family["slug"]
    stats = []
    for census in family.get("censuses", []):
        # a census of algebras of one dimension is keyed by law codes, which its page can look up; a census of
        # structures of several orders is keyed by the identifiers of its data source and is published as a table
        q, d = census["field"], family.get("dimension")
        data = folder / "census" / f"f{q}"
        data.mkdir(parents=True, exist_ok=True)
        for name in (census["table"], census["generator"]):
            incremental.copy(path.parent / name, folder / name)
        with gzip.open(path.parent / census["table"], "rt", encoding="utf-8", newline="") as handle:
            reader = csv.reader(handle)
            header = next(reader)
            rows = list(reader)
        quantity = {name: column.get("quantity") for name, column in census["columns"].items()}
        position = {quantity[name]: header.index(name) for name in header if quantity[name]}
        tr = position.get("tensor-rank")
        br = position.get("border-rank", position.get("border-rank-upper-bound"))
        orbit = position.get("orbit-size")
        counts = Counter((row[tr] if tr is not None else "", row[br] if br is not None else "") for row in rows)
        laws = sum(int(row[orbit]) for row in rows) if orbit is not None else None
        if d is None:
            stats.append({"census": census, "classes": len(rows), "laws": None, "counts": counts, "structures": True})
            continue
        key = header.index(census["key"])
        values = [census_code_value(census, d, row[key]) for row in rows]
        if values != sorted(values):
            order = sorted(range(len(rows)), key=values.__getitem__)
            rows, values = [rows[i] for i in order], [values[i] for i in order]
        chunks = [rows] if len(rows) <= CHUNK_ROWS * 20 else [rows[i:i + CHUNK_ROWS] for i in range(0, len(rows), CHUNK_ROWS)]
        for number, chunk in enumerate(chunks):
            incremental.write(data / f"{number}.csv", "".join(",".join(row) + "\n" for row in chunk))
        meta = {"field": q, "dimension": d, "key": census["key"], "header": header,
                "columns": {name: census["columns"][name] for name in header},
                "starts": [values[i * len(chunks[0])] for i in range(len(chunks))] if len(chunks) > 1 else [0]}
        incremental.write(data / "meta.json", json.dumps(meta, ensure_ascii=False))
        stats.append({"census": census, "classes": len(rows), "laws": laws, "counts": counts})
    return stats


def tensor_format(map_record, dimensions):
    """The tensor format of a map whose spaces have concrete dimensions, such as 4×4×4."""
    sizes = [space.get("dimension") or dimensions.get(space.get("object")) for space in [*map_record["inputs"], map_record["output"]]]
    if any(not isinstance(size, int) for size in sizes):
        return ""
    if map_record["kind"] in ("polynomial", "rational"):
        return f"{'×'.join(map(str, sizes[:-1]))} → {sizes[-1]}"
    return "×".join(map(str, sizes))


def uses(map_record):
    """The objects a map's spaces are built from, followed by the objects it lists as associated."""
    spaces = [s["object"] for s in [*map_record["inputs"], map_record["output"]] if s.get("object")]
    return list(dict.fromkeys(spaces + map_record.get("objects", [])))


def load_database(database, objects, maps, result_records, verifications):
    """Objects, maps, results, and references from the catalogue, in the page's own terms."""
    model = {"objects": [], "maps": [], "results": [], "references": [], "families": []}
    # the structure whose algebra R[S] each algebra is, so that a structure counts the maps of its algebra
    model["algebra_owner"] = {o["id"]: r["object"] for o in objects for r in o.get("relationships", [])
                              if r["type"] == "algebra-of"}
    dimensions = {o["id"]: o.get("dimension") for o in objects}
    results = result_records
    accepted = defaultdict(list)
    for result in results:
        if result.get("status") == "established" and result.get("review") == "accepted":
            accepted[result["map"]].append(result)
    assessed = {key for m in maps if m["id"] in accepted for key in uses(m)}
    for o in objects:
        derived = "unassessed" if o["id"] in assessed else "nothing-known"
        model["objects"].append({
            "id": o["id"], "slug": o["slug"], "name": o["name"], "symbol": o.get("symbol", ""), "summary": o.get("summary", ""),
            "dimension": pages.dimension_text(o.get("dimension")), "aliases": o.get("aliases", []), "tags": o.get("tags", []),
            "structure": o.get("structure", "algebra"),
            "status": o.get("complexity_assessment", {}).get("status", derived), "preview": False})
    for m in maps:
        objects_used = uses(m)
        derived = "unassessed" if accepted[m["id"]] else "nothing-known"
        model["maps"].append({
            "id": m["id"], "slug": m["slug"], "name": m["name"], "object": pages.algebra_of(m),
            "related": objects_used,
            "type": m.get("operation") or m["definition"].get("operation", "other"),
            "format": tensor_format(m, dimensions), "summary": m.get("summary", ""), "aliases": m.get("aliases", []), "tags": m.get("tags", []),
            "status": m.get("complexity_assessment", {}).get("status", derived), "preview": False})
    for r in results:
        checked = [verifications.get(e["verification"], {}).get("method") for e in r.get("evidence", []) if "verification" in e]
        model["results"].append({
            "id": r["id"], "title": r.get("statement", r["id"]).split("\n")[0], "map": r["map"], "format": "",
            "date": None, "exact": r["relation"] == "exact", "preview": False,
            "verification": "lean" if "proof-assistant" in checked else "sat" if "sat-certificate" in checked else "literature",
            # a Lean proof that lives in an external repository, not rebuilt for the catalogue, is tagged as such
            "external": pages.lean_external(r, verifications)})
    # a family is listed among the algebras when an algebra belongs to it or it holds a census; families of
    # maps and umbrella families whose members are other families have their own pages only
    member_of = {fid for o in objects for fid in o.get("families", [])}
    families = records(database, "family")
    member_of |= {f["parent"] for f in families if f.get("parent")}
    for f in families:
        classes = sum(c["members"] for c in f.get("censuses", []))
        model["families"].append({
            "id": f["id"], "slug": f["slug"], "name": f["name"], "summary": f["summary"],
            "tags": f.get("tags", []), "listed": bool(classes or f["id"] in member_of),
            "classes": classes, "status": "well-understood" if classes else "unassessed", "preview": False})
    for p in records(database, "reference"):
        authors = ", ".join(f'{a.get("given", "")} {a.get("family", "")}'.strip() for a in p.get("authors", []))
        model["references"].append({"id": p["id"], "title": p["title"], "authors": authors,
                                    "year": str(p.get("date", p.get("year", "")))[:4], "preview": False})
    return model


def add_preview(model, sample):
    """Merge the preview data, deriving placeholder colors from its results."""
    promoted, removed = sample.get("promoted", {}), set(sample.get("removed", []))
    hidden = set(promoted) | removed
    # results of a promoted map attach to the record that replaces it
    results = [{**r, "map": promoted.get(r["map"]) or r["map"]} for r in sample["results"] if r["map"] not in removed]
    by_map = defaultdict(list)
    for r in results:
        by_map[r["map"]].append(r)

    def derived(results):
        exact = any(r["exact"] for r in results)
        bounds = any(not r["exact"] for r in results)
        if not results:
            return "nothing-known"
        return "well-understood" if exact and not bounds else "significant-progress" if exact else "little-known"

    maps_of = defaultdict(list)
    for m in sample["maps"]:
        if m["id"] in hidden:
            continue
        maps_of[m["object"]].append(m["id"])
        model["maps"].append({**m, "aliases": m.get("aliases", []), "tags": m.get("tags", []),
                              "status": derived(by_map[m["id"]]), "preview": True})
    for o in sample["objects"]:
        if o["id"] in hidden:
            continue
        own = [r for m in maps_of[o["id"]] for r in by_map[m]]
        model["objects"].append({**o, "status": derived(own), "preview": True})
    for r in results:
        model["results"].append({"date": None, "proof": None, "reference": None, **r, "preview": True})


def complexity_status(entry):
    """A placeholder color for preview complexity data: green when every bound is exact."""
    rows = [*entry.get("tensor_rank", []), *([entry["dyadic"]] if "dyadic" in entry else [])]
    if not rows:
        return "nothing-known"
    return "well-understood" if all(str(r["lower"]) == str(r["upper"]) for r in rows) else "significant-progress"


def add_preview_records(model, extra):
    """Merge previewed maps that have their own pages, and color the maps and objects they describe."""
    complexity = extra["complexity"]
    for m in extra["maps"]:
        model["maps"].append({"id": m["id"], "slug": m["slug"], "name": m["name"], "object": m["algebra"], "type": m["operation"],
                              "format": m["format"], "aliases": m.get("aliases", []), "tags": m.get("tags", []),
                              "status": complexity_status(complexity.get(m["id"], {})), "preview": True, "page": True})
    for m in model["maps"]:
        if not m["preview"] and m["id"] in complexity:
            m["status"] = complexity_status(complexity[m["id"]])
    for o in model["objects"]:
        own = [m["status"] for m in model["maps"] if m["object"] == o["id"]]
        if not o["preview"] and o["id"] in {m["algebra"] for m in extra["maps"]}:
            o["status"] = "significant-progress" if "significant-progress" in own else "well-understood"
    for r in extra["results"]:
        model["results"].append({"date": None, "proof": None, "reference": None, **r, "preview": True})


def add_algebra_search(model, settings):
    """Every row of the algebra survey as a preview algebra, filed under a family by its type."""
    path = (ROOT / settings["csv"]).resolve()
    if not path.is_file():
        return 0
    family = {kind: tag for tag, kinds in settings["families"].items() for kind in kinds}
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    renames = settings.get("renames", {})
    # rows that a database record now describes, which appear through that record instead
    promoted = set()
    for path in sorted((ROOT / "preview" / "promoted").glob("*.yml")):
        entries = read_yaml(path) or []
        for entry in entries.get("rows", []) if isinstance(entries, dict) else entries:
            if entry.get("record") or entry.get("object"):
                promoted.add(entry["csv"])
                if entry.get("source"):
                    promoted.add(entry["source"])
    merged = {}
    for number, row in enumerate(rows, 1):
        properties = json.loads(row["properties"] or "[]")
        if "Scope: enumerated family member" in properties or row["algebra_name"] in settings.get("censused", []):
            continue
        name = renames.get(row["algebra_name"], row["algebra_name"])
        if name in promoted or row["algebra_name"] in promoted:
            continue
        if name in merged:
            # another result for a map or algebra that an earlier row already describes
            merged[name]["results"] += 1
            merged[name]["summary"] = (merged[name]["summary"].split(" The survey records")[0]
                                       + f' The survey records {merged[name]["results"]} results for it.')
            continue
        row = {**row, "algebra_name": name}
        kind = properties[1] if len(properties) > 1 else ""
        field = next((p.removeprefix("Base field ") for p in properties if p.startswith("Base field ")), "")
        lower, upper = row["tr_lower"], row["tr_upper"]
        if row["tr_known"] == "true":
            status, rank = "well-understood", f"tensor rank {lower}"
        elif lower or upper:
            status, rank = "significant-progress", f"tensor rank between {lower} and {upper}"
        else:
            status, rank = "little-known", "tensor rank unknown"
        summary = f"{kind} over {field}, {rank}." if field else f"{kind}, {rank}."
        if kind in settings.get("maps", {}):
            # a survey row that describes a map rather than an algebra
            entry = {"id": f"S{number:06d}", "slug": None, "name": row["algebra_name"], "object": None,
                     "type": settings["maps"][kind], "format": row["dimension"], "summary": summary,
                     "aliases": [], "tags": [], "status": status, "preview": True, "results": 1}
            model["maps"].append(entry)
        else:
            entry = {"id": f"S{number:06d}", "name": row["algebra_name"], "symbol": "", "dimension": row["dimension"],
                     "summary": summary, "aliases": [], "tags": [family.get(kind, "other")], "status": status,
                     "preview": True, "results": 1}
            model["objects"].append(entry)
        merged[row["algebra_name"]] = entry
    # named examples that the survey's notes list inside family rows
    examples = read_yaml((ROOT / "preview" / settings["examples"])) if settings.get("examples") else {}
    by_name = {row["algebra_name"]: row for row in rows}
    for number, law in enumerate(examples.get("laws", []), 1):
        if law["name"] in promoted:
            continue
        model["objects"].append({
            "id": f"X{number:06d}", "name": law["name"], "symbol": "", "dimension": str(law["dimension"]),
            "summary": f'{law["type"]} over ℂ, tensor rank {law["tensor_rank"]} and border rank {law["border_rank"]}.',
            "aliases": [], "tags": [law.get("category") or family.get(law["type"], "other")],
            "status": "well-understood", "preview": True})
    for number, member in enumerate(examples.get("members", []), len(examples.get("laws", [])) + 1):
        if member["name"] in promoted:
            continue
        parent = by_name[member["family"]]
        properties = json.loads(parent["properties"] or "[]")
        kind = properties[1] if len(properties) > 1 else ""
        lower, upper = parent["tr_lower"], parent["tr_upper"]
        exact = lower == upper and lower.isdigit()
        model["objects"].append({
            "id": f"X{number:06d}", "name": member["name"], "symbol": "", "dimension": "",
            "summary": (f'{kind}, tensor rank {lower}, as for every member of {member["family"]}.' if exact
                        else f'{kind}, with the bounds of {member["family"]}.'),
            "aliases": [], "tags": [member.get("category") or family.get(kind, "other")],
            "status": "well-understood" if exact else "unassessed", "preview": True})
    return len(rows)


def href(kind, record):
    """The page of a catalogue record, or its entry on the all-entries page."""
    folder = {"algebra": "objects", "map": "maps"}.get(kind)
    if folder and record.get("slug") and (not record["preview"] or record.get("page")):
        return f"{folder}/{record['slug']}/"
    return "all/#" + anchor(kind, record["id"])


def anchor(kind, record_id):
    return f"{kind}-{record_id}"


# a family card lists this many entries and links to the search page for the rest
CARD_ENTRIES = 6


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def map_type_label(settings, kind):
    return settings["map_types"].get(kind, kind.replace("-", " ").capitalize())


def show_all(count, query):
    if count <= CARD_ENTRIES:
        return ""
    return f'<li class="show-all"><a href="search/?{query}">Show all {count:,}</a></li>'


def family_meta(family):
    """The size of a census family, or that a family only groups other families and algebras."""
    return f'{family["classes"]:,} classes' if family["classes"] else "family"


def page_additions(database, paths):
    """Walk history once for both record types. Follow renamed files back to their creation."""
    if not (database / ".git").exists():
        return {}
    try:
        if subprocess.check_output(["git", "rev-parse", "--is-shallow-repository"], cwd=database,
                                   text=True, stderr=subprocess.DEVNULL).strip() != "false":
            return {}
        log = incremental.git_log(database, "--format=@%ct", "--name-status", "--find-renames", "--diff-filter=AR",
                                  "--", "objects", "maps")
    except (OSError, subprocess.CalledProcessError):
        return {}
    pending = {path.relative_to(database).as_posix(): r["id"] for r, path in paths}
    added = {}
    for line in log.splitlines():
        if line.startswith("@"):
            instant = int(line[1:])
        elif line.startswith(("A\t", "R")):
            fields = line.split("\t")
            key = pending.pop(fields[-1], None)
            if key and fields[0] == "A":
                added[key] = instant
            elif key:
                pending[fields[1]] = key
    return added


def page_order(model):
    """Newest first, with stable ID ordering inside a commit or an archive without history."""
    dates = model.get("added", {})
    def order(record):
        key = record["id"]
        return (not record["preview"], dates.get(key, 0), int(key[1:]) if key[1:].isdigit() else 0, key)
    return sorted([*model["objects"], *model["maps"]], key=order, reverse=True)


def added_date(model, key):
    instant = model.get("added", {}).get(key)
    return datetime.fromtimestamp(instant, timezone.utc).date().isoformat() if instant is not None else ""


def family_groups(model, settings):
    """Use identical category membership for the cards and their Show all links."""
    groups = [(c, []) for c in settings["categories"]]
    for o in [*model["families"], *model["objects"]]:
        if not o.get("listed", True):
            continue
        tags = set(o["tags"])
        eligible = [(c, rows) for c, rows in groups if o.get("structure", "algebra") in c.get("kinds", ["algebra"])]
        matched = [(c, rows) for c, rows in eligible if tags.intersection(c["tags"])]
        if not matched and "classes" not in o:
            matched = [(c, rows) for c, rows in eligible if "other" in c["tags"]]
        for _, rows in matched:
            rows.append(o)
    return sorted(((c, rows) for c, rows in groups if rows),
                  key=lambda item: (-len(item[1]), item[0]["title"].casefold()))


def map_counts(model):
    counts = Counter()
    owners = model.get("algebra_owner", {})
    for m in model["maps"]:
        # Match the object page, counting a map once even when it uses several related objects.
        keys = {m["object"], *m.get("related", [])} - {None}
        counts.update(keys | {owners[key] for key in keys if key in owners})
    return counts


def catalogue_page(model, settings, preview):
    objects, maps, results = model["objects"], model["maps"], model["results"]
    counts = map_counts(model)
    censuses = [f for f in model["families"] if f["classes"]]
    stats = (f'{len(objects):,} distinct objects · {sum(f["classes"] for f in censuses):,} classified members of families · '
             f'{len(maps):,} maps · {sum(r["exact"] for r in results):,} exact results · '
             f'{sum(r["verification"] == "lean" for r in results):,} Lean proofs')

    families = []
    for category, members in family_groups(model, settings):
        members.sort(key=lambda o: (-o.get("classes", counts[o["id"]]), o["name"].casefold()))
        rows = "".join(
            (f'<li>{dot(o["status"])}<a href="families/{o["slug"]}/">{escape(o["name"])}</a>'
             f'<span class="entry-meta">{family_meta(o)}</span></li>' if "classes" in o else
             f'<li>{dot(o["status"])}<a href="{href("algebra", o)}">{escape(o["name"])}</a>{preview_mark(o)}'
             f'<span class="entry-symbol">{escape(o["symbol"])}</span>'
             f'<span class="entry-meta">{counts[o["id"]]} map{"" if counts[o["id"]] == 1 else "s"}</span></li>')
            for o in members[:CARD_ENTRIES]) + show_all(len(members), f"family={slug(category['title'])}")
        # the simple groups lead with their periodic table
        if "simple-group" in category["tags"] and (ROOT / "content" / "periodic-table.yml").is_file():
            rows = ('<li><a href="../results/periodic-table/">Periodic table of the finite simple groups</a>'
                    '<span class="entry-meta">all families</span></li>') + rows
        body = f'<ul class="entry-list">{rows}</ul>' if members else '<p class="empty">No entries yet.</p>'
        # a small icon drawn from the category's figure leads each card
        icon = figures.category_icon(category)
        # one name per grid lets a single card stay open, and the open card's list floats over the cards below it
        families.append(f'<details class="family{" with-icon" if icon else ""}" name="objects"><summary>{icon}<span class="family-title">{escape(category["title"])}</span>'
                        f'<span class="family-count">{len(members):,}</span>{status_bar([o["status"] for o in members])}</summary>'
                        f'<div class="family-panel">{body}</div></details>')

    types = defaultdict(list)
    for m in maps:
        types[map_type_label(settings, m["type"])].append(m)
    type_boxes = "".join(
        f'<details class="family" name="maps"><summary><span class="family-title">{escape(label)}</span><span class="family-count">{len(group):,}</span>'
        f'{status_bar([m["status"] for m in group])}</summary><div class="family-panel"><ul class="entry-list">'
        + "".join(f'<li>{dot(m["status"])}<a href="{href("map", m)}">{escape(m["name"])}</a>{preview_mark(m)}'
                  f'<span class="entry-meta">{escape(m["format"])}</span></li>' for m in sorted(group, key=pages.map_order)[:CARD_ENTRIES])
        + show_all(len(group), f"type={slug(label)}") + "</ul></div></details>" for label, group in sorted(types.items(), key=lambda item: (-len(item[1]), item[0].casefold())))

    object_ids = {o["id"] for o in objects}
    recent_rows = []
    for record in page_order(model):
        kind = "algebra" if record["id"] in object_ids else "map"
        path = href(kind, record)
        if path.startswith("all/"):
            continue
        date = added_date(model, record["id"])
        stamp = f'<time datetime="{date}">{date}</time>' if date else ""
        label = "Object" if kind == "algebra" else "Map"
        recent_rows.append(f'<li><a href="{path}">{dot(record["status"])}<span class="kind">{label}</span>'
                           f'<span>{escape(record["name"])}</span>{preview_mark(record)}'
                           f'<span class="entry-meta">{record["id"]}</span>{stamp}</a></li>')
        if len(recent_rows) == 5:
            break

    legend = "".join(f'<li>{dot(s)}{label}</li>' for s, (label, _) in STATUSES.items())
    body = f"""<section class="hero">
<h1>Catalogue</h1>
<form class="search catalogue-search" action="search/" method="get" role="search">
<p class="lede">Browse the objects and maps indexed in the Open TANUKI database and learn about their computational complexity.</p>
<label class="sr-only" for="q">Search the catalogue</label>
<input id="q" name="q" type="search" placeholder="Search objects, maps, IDs or formats such as 4×4×4" autocomplete="off">
<button type="submit">Search</button>
</form>
<div id="search-results" class="search-results" hidden></div>
<p class="stats">{stats}</p>
</section>
<section class="block" aria-labelledby="families-title">
<h2 id="families-title">Families</h2>
<div class="family-grid">{"".join(families)}</div>
<ul class="legend" aria-label="Status colors">{legend}</ul>
</section>
<section class="block" aria-labelledby="types-title">
<h2 id="types-title">Browse by map type</h2>
<div class="family-grid">{type_boxes}</div>
</section>
<section class="block" id="recent" aria-labelledby="recent-title">
<h2 id="recent-title">Recent additions</h2>
<ul class="recent-list">{"".join(recent_rows)}</ul>
<a class="see-more" href="search/">See more <span aria-hidden="true">→</span></a>
</section>
<script src="../assets/search-index.js"></script>
<script src="../assets/search.js"></script>"""
    return page("Catalogue", body, "catalogue", preview, root="../")


def verification_badge(result, root=""):
    """The verification of a result, linked to its proof graph, where root leads from the page to the site root, and
    tagged when its Lean proofs lie in an external repository."""
    label = VERIFICATION.get(result["verification"], result["verification"])
    if result["verification"] == "lean" and result.get("external"):
        label += pages.external_tag()
    badge = f'<span class="badge {result["verification"]}">{label}</span>'
    if result.get("proof"):
        # a proof given as a relative address names a proof graph, which lives in the graphs folder of the site
        target = result["proof"] if "://" in result["proof"] else f'{root}graphs/{result["proof"].removeprefix("../")}'
        return f'<a class="badge {result["verification"]}" href="{escape(target)}">{label} · proof graph</a>'
    return badge


def on_line(m, objects):
    """The object a map acts on, or its own summary for a map that belongs to no catalogue object."""
    if m["object"] in objects:
        return "On " + escape(objects[m["object"]]["name"])
    return escape(m.get("summary") or (f"On {m['object']}" if m["object"] else ""))


def all_page(model, preview):
    """Every entry on one page, which the search form falls back to without JavaScript."""
    objects = {o["id"]: o for o in model["objects"]}
    maps = {m["id"]: m for m in model["maps"]}
    # the formulas in reference titles are typeset as on the record pages
    math = pages.MathML()
    rows = {
        "Algebras": [(anchor("algebra", o["id"]), o, f'{dot(o["status"])}<strong>{escape(o["name"])}</strong>{preview_mark(o)}'
                      f'<span class="entry-symbol">{escape(o["symbol"])}</span><span class="entry-meta">{"dimension " + escape(o["dimension"]) if o["dimension"] else ""}</span>'
                      f'<p>{escape(o["summary"])}</p>') for o in sorted(model["objects"], key=lambda o: o["name"])],
        "Maps": [(anchor("map", m["id"]), m, f'{dot(m["status"])}<strong>{escape(m["name"])}</strong>{preview_mark(m)}'
                  f'<span class="entry-meta">{escape(m["format"])}</span>'
                  f'<p>{on_line(m, objects)}</p>')
                 for m in sorted(model["maps"], key=lambda m: (objects[m["object"]]["name"] if m.get("object") in objects else m["name"], pages.map_order(m)))],
        "Results": [(anchor("result", r["id"]), r, f'<strong>{escape(r["title"])}</strong>{preview_mark(r)}'
                     f'<span class="entry-meta">{escape(r.get("format") or "")}{" · " + r["date"] if r.get("date") else ""}</span>'
                     f'<p>{escape(maps[r["map"]]["name"]) if r["map"] in maps else ""} <span class="badges">{verification_badge(r, "../../")}</span></p>')
                    for r in sorted(model["results"], key=lambda r: r["title"])],
        "References": [(anchor("reference", p["id"]), p, f'<strong>{pages.title_html(p["title"], math)}</strong>'
                        f'<span class="entry-meta">{escape(p["id"])}</span><p>{escape(p["authors"])} {escape(p["year"])}</p>')
                       for p in model["references"]],
    }
    sections = "".join(
        f'<section class="block"><h2>{kind} ({len(entries)})</h2><ul class="all-list">'
        + "".join(f'<li id="{key}">{content}</li>' for key, _, content in entries) + "</ul></section>"
        for kind, entries in rows.items())
    body = (f'<section class="hero"><h1>All entries</h1><p class="lede">Every algebra, map, result, and reference in the catalogue. '
            f'Use your browser\'s find command to search this page.</p></section>{sections}')
    return math.finish({"page": page("All entries", body, "all", preview, root="../../")})["page"]


def graphs_page(graphs, preview):
    """Every proof graph: the overview of the lean-proofs framework with its chapters, then the graphs of each paper
    or repository, then the graphs of catalogue results proved in the lean-proofs library."""
    entries = []
    for directory in sorted((graphs / "graphs").glob("*/")) if graphs.is_dir() else []:
        if not (directory / "graph.yml").is_file() or not (directory / "manifest.json").is_file():
            continue
        info = read_yaml(directory / "graph.yml")
        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        project = read_yaml(graphs / "projects" / info["project"] / "project.yml")
        entries.append({"slug": info["slug"], "id": info["id"], "title": manifest["title"], "project": info["project"],
                        "project_name": project["name"], "summary": " ".join(info.get("summary", "").split()),
                        "statements": len(manifest["nodes"]), "definitions": len(manifest.get("definitions", []))})

    def item(e, note=""):
        size = f'{e["statements"]} statements' + (f' and {e["definitions"]} definitions' if e["definitions"] else "")
        return (f'<li id="{escape(e["slug"])}"><strong><a href="{escape(e["slug"])}/">{escape(e["title"])}</a></strong>'
                f'<span class="entry-meta">{escape(e["id"])} · {size}{note}</span><p>{escape(e["summary"])}</p></li>')

    overview = [e for e in entries if e["slug"] == "lean-proofs-framework"]
    chapters = sorted((e for e in entries if e["slug"].startswith("lean-proofs-") and e not in overview), key=lambda e: e["id"])
    results = [e for e in entries if e["project"] == "lean-proofs" and e not in overview and e not in chapters]
    sections = []
    if overview or chapters:
        sections.append(
            '<section class="block"><h2>The lean-proofs framework</h2><p class="lede">The lean-proofs library holds the shared '
            'framework on which the Lean proofs of the catalogue rest. The overview shows every documented theorem of the '
            'framework with the definitions it uses, several hundred nodes that take a while to load, and the chapters show '
            'the same statements one area at a time.</p><ul class="all-list">'
            + "".join(item(e, " · overview") for e in overview) + "".join(item(e) for e in chapters) + "</ul></section>")
    for project in sorted({e["project"] for e in entries} - {"lean-proofs"}):
        group = sorted((e for e in entries if e["project"] == project), key=lambda e: e["id"])
        sections.append(f'<section class="block"><h2>{escape(group[0]["project_name"])}</h2><ul class="all-list">'
                        + "".join(item(e) for e in group) + "</ul></section>")
    if results:
        sections.append('<section class="block"><h2>Catalogue results in the lean-proofs library</h2><ul class="all-list">'
                        + "".join(item(e) for e in sorted(results, key=lambda e: e["id"])) + "</ul></section>")
    body = ('<section class="hero"><h1>Proof graphs</h1><p class="lede">A proof graph shows the statements of a group of '
            'Lean proofs, from the definitions at the bottom to the results at the top. Every statement is given in words '
            'above its Lean form, a solid arrow means that one proof uses another statement, and a dotted arrow leads from '
            'a definition to the statements that are about it. Selecting a statement shows what it uses and what uses it.'
            f'</p></section>{"".join(sections)}')
    return page("Proof graphs", body, "graphs", preview, root="../")


def search_icons(model, settings, categories):
    """Choose by configured category order, independent of changing family sizes."""
    priority = {slug(c["title"]): i for i, c in enumerate(settings["categories"])
                if (figure := figures.for_category(c)) and figure.icon}
    icons = {}

    def from_tags(record):
        category = figures.category_for(record, settings["categories"])
        if category and (name := slug(category["title"])) in priority:
            icons[record["id"]] = name

    for key, memberships in categories.items():
        choices = [name for name in memberships if name in priority]
        if choices:
            icons[key] = min(choices, key=priority.get)
    # Family pages can be searchable even when they are not themselves category members.
    for family in model["families"]:
        if family["id"] not in icons:
            from_tags(family)
    # A group algebra represents its underlying group in the catalogue, including its maps.
    for algebra, owner in model.get("algebra_owner", {}).items():
        if owner in icons:
            icons[algebra] = icons[owner]
    for m in model["maps"]:
        owner = next((key for key in (m["object"], *m.get("related", [])) if key in icons), None)
        if owner:
            icons[m["id"]] = icons[owner]
        else:
            from_tags(m)
    return icons


def search_index(model, settings):
    """Store pages in the order of Recent additions, then searchable secondary records."""
    entries = []
    counts = map_counts(model)
    objects = {o["id"]: o for o in model["objects"]}
    categories = defaultdict(list)
    groups = {"family": {}, "type": {}}
    for category, members in family_groups(model, settings):
        key = slug(category["title"])
        groups["family"][key] = category["title"]
        for o in members:
            categories[o["id"]].append(key)
    icons = search_icons(model, settings, categories)

    def entry(r, kind, name, path, detail, terms, **extra):
        summary = r.get("summary", "")
        icon = icons.get(r["map"] if kind == "Result" else r["id"])
        if icon:
            extra["icon"] = icon
        text = " ".join([*terms, *r.get("aliases", []), *r.get("tags", [])])
        entries.append(dict(kind=kind, id=r["id"], name=name, href="catalogue/" + path, detail=detail,
                            status=r.get("status"), summary=summary, text=text,
                            date=added_date(model, r["id"]), preview=r["preview"], **extra))

    for r in page_order(model):
        key = r["id"]
        if key in objects:
            n = counts[key]
            dim = r.get("dimension")
            detail = (f"Dimension {dim} · " if dim else "") + f'{n:,} map{"" if n == 1 else "s"}'
            entry(r, "Object", r["name"], href("algebra", r), detail, [r.get("symbol", "")],
                  families=categories[key], label=r.get("structure", "algebra").replace("-", " ").capitalize())
        else:
            label = map_type_label(settings, r["type"])
            groups["type"][slug(label)] = label
            owner = objects.get(r["object"], {}).get("name", "")
            entry(r, "Map", r["name"], href("map", r), r.get("format", ""), [r["type"], label, owner],
                  type=slug(label), label=owner or label)
    for f in model["families"]:
        entry(f, "Family", f["name"], f'families/{f["slug"]}/', family_meta(f), [], families=categories[f["id"]])
    for r in model["results"]:
        entry(r, "Result", r["title"], "all/#" + anchor("result", r["id"]), r.get("format") or "",
              [r["map"], r["verification"]])
    for p in model["references"]:
        entry(p, "Reference", p["title"], "all/#" + anchor("reference", p["id"]), p["year"], [p["authors"]])
    data = json.dumps(entries, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return (f"window.SEARCH_INDEX = {data};\nwindow.SEARCH_GROUPS = {json.dumps(groups, ensure_ascii=False)};\n"
            f"window.SEARCH_STATUSES = {json.dumps(STATUSES)};\n")


def search_page(preview, settings):
    # Keep one copy of each drawing on the directory page, outside the shared search index.
    symbols = "".join(f'<symbol id="family-{slug(c["title"])}">{icon}</symbol>'
                      for c in settings["categories"] if (icon := figures.category_icon(c)))
    sprite = f'<svg width="0" height="0" aria-hidden="true" style="position:absolute"><defs>{symbols}</defs></svg>'
    body = """<section class="hero results-head">
<h1>Catalogue search</h1>
<div class="result-search">
<form class="search" action="./" method="get" role="search">
<label class="sr-only" for="q">Search the catalogue</label>
<input id="q" name="q" type="search" placeholder="Search objects, maps, IDs or formats such as 4×4×4" autocomplete="off" aria-controls="search-results">
<button type="submit">Search</button>
</form>
<div id="search-results" class="search-results" hidden></div>
</div></section>
<noscript>Search requires JavaScript. <a href="../all/">Browse all entries</a></noscript>
<section id="feed" aria-label="Catalogue entries">
<div class="result-controls algorithm-controls catalogue-controls">
<span id="found" role="status"></span>
<label>Show <select id="kind"><option value="pages">Objects and maps</option><option value="Object">Objects</option>
<option value="Map">Maps</option><option value="Family">Families</option><option value="Result">Results</option>
<option value="Reference">References</option><option value="all">All records</option></select></label>
<label>Sort by <select id="sort"><option value="recent">Most recent</option><option value="name">Name</option>
<option value="id">ID</option></select></label>
<label>Per page <select id="size"><option>10</option><option>25</option><option>50</option><option>100</option></select></label>
</div>
<ol id="result-list"></ol>
<nav id="result-pages" aria-label="Catalogue pages"></nav></section>
<script src="../../assets/search-index.js"></script>
<script src="../../assets/search.js"></script>"""
    return page("Catalogue search", sprite + body, "catalogue", preview, root="../../")


def content_for(kind):
    """Page content files, keyed by the record they describe."""
    files = sorted((ROOT / "content" / kind).glob("*.yml"))
    return {data["record"]: data for data in map(read_yaml, files)}


def write_record_pages(database, settings, out, extra, graphs, objects, maps, result_records,
                       verifications, verified_theorems, release=False, circuit_tool=None):
    """An article for every object and map in the catalogue, with formulas typeset by KaTeX.

    extra holds previewed maps, complexity entries, notes, and references, which are empty without the preview. The
    record pages go to the catalogue folder of the site, and the results feed and the periodic table to the results
    folder."""
    catalogue = out / "catalogue"
    references = records(database, "reference")
    data = {"objects": objects, "families": records(database, "family"),
            "maps": maps + [{**m, "preview": True} for m in extra.get("maps", [])],
            "results": result_records, "domains": {d["id"]: d for d in records(database, "domain")},
            "complexity": extra.get("complexity", {}), "models": extra.get("models", {}), "notes": extra.get("notes", {}),
            "references": extra.get("references", {}), "measures": versioned(database, "measure"),
            "model_records": versioned(database, "model"),
            "verifications": verifications, "verified_theorems": verified_theorems, "graphs": graph_links(graphs), "property_graphs": property_graph_links(graphs),
            "catalogue_references": {p["id"]: pages.reference_entry(p) for p in references},
            # the questions that name a map or an object link its page to their research page under results/
            "questions": records(database, "question"), "question_pages": results.PROJECTS}
    object_content, map_content, family_content = content_for("objects"), content_for("maps"), content_for("families")
    math = pages.MathML()
    # tables typeset formulas such as 7n and O(N log N) in their bounds
    data["math"] = math
    # an algebra R[S] without a figure of its own shows the figure of its structure S
    data["object_content"] = object_content
    # every page lists maps in the site-wide order: the defining product, addition, the other natural maps, and the
    # commutator and associator
    data["maps"].sort(key=pages.map_order_among(data["maps"]))
    documents = {}
    snapshots = measurements.load(maps)
    # In release, draw measured circuits when the optional viewer is available.
    # Every remaining circuit gets a program page from the same records as the cards.
    keys = [key for snapshot in snapshots.values() for key in snapshot["circuits"] if key.startswith("C")]
    if (keys or not release) and circuit_tool and (circuit_tool / "circuit_graph.py").is_file():
        documents.update(circuit_pages.build(circuit_tool, database, out, math, keys if release else None))
    data["circuit_sections"] = algorithms.publish(
        out, database, documents, maps, objects, records(database, "algorithm"),
        records(database, "circuit", with_paths=True), records(database, "implementation"), snapshots)
    for o in data["objects"]:
        documents[f"catalogue/objects/{o['slug']}/index.html"] = pages.object_page(o, object_content.get(o["id"], {}), data, settings, math)
    for m in data["maps"]:
        owner = pages.algebra_of(m)
        documents[f"catalogue/maps/{m['slug']}/index.html"] = pages.map_page(
            m, map_content.get(m["id"], {}), object_content.get(owner, {}), data, settings, math)
    for f, path in records(database, "family", with_paths=True):
        stats = publish_census(f, path, catalogue) if f.get("censuses") else []
        documents[f"catalogue/families/{f['slug']}/index.html"] = pages.family_page(f, data, stats, math, family_content.get(f["id"]), settings)
    # the periodic table of the finite simple groups, drawn from its column data once the groups are recorded
    table_path = ROOT / "content" / "periodic-table.yml"
    if table_path.is_file():
        documents["results/periodic-table/index.html"] = pages.periodic_table_page(read_yaml(table_path), data, math)
    results.publish(out, database, data, references, settings, table_path.is_file(), release)
    for path, text in math.finish(documents).items():
        incremental.write(out / path, text)


def home_page():
    """A placeholder for the home page, which the logo and name in the header lead to."""
    sections = [("catalogue/", "Catalogue", "Algebras, the maps they define, and the bounds on their complexity."),
                ("results/", "Results", "Every result by date, with its proof."),
                ("graphs/", "Proof graphs", "The statements of the Lean proofs and how they depend on each other."),
                ("algorithms/", "Algorithms", "Search algorithms and circuits by map, object, or operation count."),
                ("resources/", "Resources", ""), ("about/", "About", "")]
    items = "".join(f'<li><a href="{href}">{label}</a>{f"<p>{text}</p>" if text else ""}</li>' for href, label, text in sections)
    body = (f'<section class="hero"><h1>Open TANUKI</h1><p class="lede">{SLOGAN}</p></section><ul class="all-list">{items}</ul>')
    return page("Home", body, None, False)


def link_graphs(graphs, folder):
    """Link each built proof graph into the graphs folder of the site, so that its address is graphs/slug/."""
    folder.mkdir(parents=True, exist_ok=True)
    for built in sorted((graphs / "build").glob("*/")) if (graphs / "build").is_dir() else []:
        if not (built / "index.html").is_file():
            continue
        link = folder / built.name
        if link.is_symlink() or not link.exists():
            link.unlink(missing_ok=True)
            link.symlink_to(os.path.relpath(built, folder), target_is_directory=True)


def write_page(out, name, text):
    """A top-level page, written as the index of its own folder so that its address is name/ rather than a file."""
    incremental.write(out / name / "index.html", text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=ROOT.parent / "database", help="checkout of the database repository")
    parser.add_argument("--output", type=Path, default=ROOT / "public", help="directory for the built site")
    parser.add_argument("--graphs", type=Path, default=ROOT.parent / "proof-graphs", help="checkout of the proof-graphs repository")
    parser.add_argument("--circuit-graph", type=Path, default=ROOT.parent / "circuit-graph",
                        help="checkout of the circuit-graph tool, which draws the circuit pages of the preview")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true", help="include the preview catalogue")
    mode.add_argument("--no-preview", action="store_true", help="build the public catalogue")
    mode.add_argument("--release", action="store_true", help="build the public catalogue (the default)")
    parser.add_argument("--attestations", type=Path, help="JSON verification receipts for research theorems")
    args = parser.parse_args()
    settings = read_yaml(ROOT / "site.yml")
    database = args.database.resolve()
    preview = args.preview
    release = not preview
    object_files, map_files = (records(database, k, with_paths=True) for k in ("object", "map"))
    objects, maps = [r for r, _ in object_files], [r for r, _ in map_files]
    result_records = records(database, "result")
    verifications = {v["id"]: v for v in records(database, "verification")}
    verified_theorems = set()
    if release:
        publication = frontier.database_module(database, "publication")
        selected = publication.release_results(result_records, verifications.values())
        result_records = list(selected.values())
        receipts = json.loads(args.attestations.read_text()) if args.attestations else []
        attestations = publication.checked_attestations(receipts)
        verified_theorems = {t["id"] for t in records(database, "theorem")
                             if publication.theorem_verified(t, attestations)}
        graph_nodes = publication.proof_graph_nodes(args.graphs.resolve(), require_built=True)
        references = {r["id"]: r for r in records(database, "reference")}
        for obj in objects:
            key = obj["id"]
            obj["properties"] = [prop for prop in obj.get("properties", [])
                                 if publication.property_verified(prop.get("proof", {}), key, references,
                                                                  graph_nodes, attestations)]
            if "relationships" in obj:
                obj["relationships"] = [
                    edge for edge in obj["relationships"] if "proof" not in edge
                    or publication.property_verified(edge["proof"], key, references, graph_nodes, attestations)
                ]
        for record in objects + maps:
            if any(key not in selected for key in record.get("complexity_assessment", {}).get("based_on", [])):
                del record["complexity_assessment"]
    model = load_database(database, objects, maps, result_records, verifications)
    model["added"] = page_additions(database, object_files + map_files)
    extra = {}
    if preview:
        add_preview(model, read_yaml(ROOT / "preview/sample.yml"))
        extra = read_yaml(ROOT / "preview/quaternions.yml")
        add_preview_records(model, extra)
        add_algebra_search(model, read_yaml(ROOT / "preview/algebra-search.yml"))
    out = args.output
    (out / "assets").mkdir(parents=True, exist_ok=True)
    # every file goes through one writer, which skips unchanged files and removes the ones no longer built
    incremental.output = incremental.Output(out)
    incremental.write(out / "index.html", home_page())
    write_page(out, "catalogue", catalogue_page(model, settings, preview))
    write_page(out, "catalogue/all", all_page(model, preview))
    write_page(out, "graphs", graphs_page(args.graphs.resolve(), preview))
    link_graphs(args.graphs.resolve(), out / "graphs")
    write_record_pages(database, settings, out, extra, args.graphs.resolve(), objects, maps, result_records,
                       verifications, verified_theorems, release, args.circuit_graph.resolve())
    incremental.write(out / "assets/search-index.js", search_index(model, settings))
    write_page(out, "catalogue/search", search_page(preview, settings))
    write_page(out, "resources", resources.resources_page())
    write_page(out, "about", page("About", '<section class="hero"><h1>About</h1></section>', "about", False, root="../"))
    for name in ("results.js", "algorithms.js", "algorithm-cards.js", "copy-call.js", "site.css", "search.js", "census.js", "opentanuki.png", "open-tanuki-celestial-atlas.svg"):
        incremental.copy(ROOT / "assets" / name, out / "assets" / name)
    incremental.copytree(ROOT / "assets/fonts", out / "assets/fonts")
    changes = incremental.output.finish()
    print(f"Built {out} with {len(model['objects'])} objects, {len(model['maps'])} maps, and {len(model['results'])} results; "
          f"{changes['written']} of {changes['files']} files changed, {changes['removed']} removed")


if __name__ == "__main__":
    main()
