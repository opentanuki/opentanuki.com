#!/usr/bin/env python3
"""Build the Open TANUKI catalogue pages from the database records."""

import argparse
from collections import Counter, defaultdict
import csv
import gzip
from html import escape
import json
import os
from pathlib import Path
import re
import shutil

import yaml

from layout import STATUSES, dot, page, preview_mark, status_bar
import algorithms
import circuit_pages
import quaternion_cards
import results
import figures
import frontier
import pages

ROOT = Path(__file__).resolve().parents[1]
VERIFICATION = {"lean": "Lean-verified", "sat": "SAT-certified", "literature": "Published", "written": "Written proof"}


def read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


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
            shutil.copyfile(path.parent / name, folder / name)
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
            (data / f"{number}.csv").write_text("".join(",".join(row) + "\n" for row in chunk), encoding="utf-8")
        meta = {"field": q, "dimension": d, "key": census["key"], "header": header,
                "columns": {name: census["columns"][name] for name in header},
                "starts": [values[i * len(chunks[0])] for i in range(len(chunks))] if len(chunks) > 1 else [0]}
        (data / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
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
    for o in objects:
        own = [m["id"] for m in maps if o["id"] in uses(m)]
        derived = "unassessed" if any(accepted[m] for m in own) else "nothing-known"
        model["objects"].append({
            "id": o["id"], "slug": o["slug"], "name": o["name"], "symbol": o.get("symbol", ""), "summary": o.get("summary", ""),
            "dimension": pages.dimension_text(o.get("dimension")), "aliases": o.get("aliases", []), "tags": o.get("tags", []),
            "structure": o.get("structure", "algebra"),
            "status": o.get("complexity_assessment", {}).get("status", derived), "preview": False})
    for m in maps:
        objects_used = uses(m)
        derived = "unassessed" if accepted[m["id"]] else "nothing-known"
        model["maps"].append({
            "id": m["id"], "slug": m["slug"], "name": m["name"], "object": objects_used[0] if objects_used else None,
            "type": m.get("operation") or m["definition"].get("operation", "other"),
            "format": tensor_format(m, dimensions), "aliases": m.get("aliases", []), "tags": m.get("tags", []),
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
            "tags": f.get("tags", []) if classes or f["id"] in member_of else [],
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


def catalogue_page(model, settings, preview):
    objects, maps, results = model["objects"], model["maps"], model["results"]
    maps_by_object = defaultdict(list)
    for m in maps:
        maps_by_object[m["object"]].append(m)
        # a structure lists the maps of its algebra R[S] as its own
        if m["object"] in model.get("algebra_owner", {}):
            maps_by_object[model["algebra_owner"][m["object"]]].append(m)
    censuses = [f for f in model["families"] if f["classes"]]
    stats = (f'{len(objects):,} distinct objects · {sum(f["classes"] for f in censuses):,} classified members of families · '
             f'{len(maps):,} maps · {sum(r["exact"] for r in results):,} exact results · '
             f'{sum(r["verification"] == "lean" for r in results):,} Lean proofs')

    families = []
    # a category with kinds collects structures of those kinds, and one without collects algebras and families of
    # algebras, so that a loop and its loop algebra fall in different categories
    def fits(o, category):
        return o.get("structure", "algebra") in category.get("kinds", ["algebra"])

    # an algebra whose tags match no category is listed under the category tagged other
    listed = {o["id"] for o in [*model["families"], *objects]
              if any(set(o["tags"]) & set(c["tags"]) and fits(o, c) for c in settings["categories"] if "other" not in c["tags"])}
    for category in settings["categories"]:
        members = sorted((o for o in [*model["families"], *objects] if fits(o, category)
                          and (set(o["tags"]) & set(category["tags"])
                               or ("other" in category["tags"] and o["id"] not in listed and "classes" not in o))),
                         key=lambda o: (not o.get("classes"), o["name"]))
        if not members:
            continue
        rows = "".join(
            (f'<li>{dot(o["status"])}<a href="families/{o["slug"]}/">{escape(o["name"])}</a>'
             f'<span class="entry-meta">{family_meta(o)}</span></li>' if "classes" in o else
             f'<li>{dot(o["status"])}<a href="{href("algebra", o)}">{escape(o["name"])}</a>{preview_mark(o)}'
             f'<span class="entry-symbol">{escape(o["symbol"])}</span>'
             f'<span class="entry-meta">{len(maps_by_object[o["id"]])} map{"" if len(maps_by_object[o["id"]]) == 1 else "s"}</span></li>')
            for o in members[:CARD_ENTRIES]) + show_all(len(members), f"family={slug(category['title'])}")
        # the simple groups lead with their periodic table
        if "simple-group" in category["tags"] and (ROOT / "content" / "periodic-table.yml").is_file():
            rows = ('<li><a href="../results/periodic-table/">Periodic table of the finite simple groups</a>'
                    '<span class="entry-meta">all families</span></li>') + rows
        body = f'<ul class="entry-list">{rows}</ul>' if members else '<p class="empty">No entries yet.</p>'
        # a small icon drawn from the category's figure leads each card
        icon = figures.category_icon(category)
        families.append(f'<details class="family{" with-icon" if icon else ""}"><summary>{icon}<span class="family-title">{escape(category["title"])}</span>'
                        f'<span class="family-count">{len(members):,}</span>{status_bar([o["status"] for o in members])}</summary>{body}</details>')

    types = defaultdict(list)
    for m in maps:
        types[map_type_label(settings, m["type"])].append(m)
    type_boxes = "".join(
        f'<details class="family"><summary><span class="family-title">{escape(label)}</span><span class="family-count">{len(group):,}</span>'
        f'{status_bar([m["status"] for m in group])}</summary><ul class="entry-list">'
        + "".join(f'<li>{dot(m["status"])}<a href="{href("map", m)}">{escape(m["name"])}</a>{preview_mark(m)}'
                  f'<span class="entry-meta">{escape(m["format"])}</span></li>' for m in sorted(group, key=pages.map_order)[:CARD_ENTRIES])
        + show_all(len(group), f"type={slug(label)}") + "</ul></details>" for label, group in sorted(types.items()))

    recent = sorted((r for r in results if r.get("date")), key=lambda r: (r["date"], r["title"]), reverse=True)[:8]
    recent_rows = "".join(
        f'<li><time datetime="{r["date"]}">{r["date"]}</time><a href="all/#{anchor("result", r["id"])}">{escape(r["title"])}</a>{preview_mark(r)}'
        f'<span class="badges">{verification_badge(r, "../")}</span></li>' for r in recent)

    legend = "".join(f'<li>{dot(s)}{label}</li>' for s, (label, _) in STATUSES.items())
    body = f"""<section class="hero">
<h1>Catalogue</h1>
<p class="lede">What is known about computing multilinear and polynomial maps: algebras, the maps they define, and the bounds on their complexity.</p>
<form class="search" action="search/" method="get" role="search">
<label class="sr-only" for="q">Search the catalogue</label>
<input id="q" name="q" type="search" placeholder="Search algebras, maps, IDs such as P000002, or formats such as 4×4×4" autocomplete="off">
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
<h2 id="recent-title">Recent results</h2>
<p><a href="../results/">Browse all results →</a></p>
<ul class="recent-list">{recent_rows}</ul>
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


def search_index(model, settings):
    """Entries for the client-side search, each with the text that a query can match and its address relative to the
    site root."""
    def normalize(text):
        text = str(text).lower()
        return re.sub(r"\s*[×x*]\s*", "×", text)

    entries = []
    for o in model["objects"]:
        entries.append({"kind": "Algebra", "id": o["id"], "name": o["name"], "detail": o["symbol"], "status": STATUSES[o["status"]][1],
                        "href": "catalogue/" + href("algebra", o), "tags": o["tags"],
                        "text": normalize(" ".join([o["name"], o["id"], o["symbol"], *o["aliases"], *o["tags"], o["summary"]]))})
    for m in model["maps"]:
        entries.append({"kind": "Map", "id": m["id"], "name": m["name"], "detail": m["format"], "status": STATUSES[m["status"]][1],
                        "href": "catalogue/" + href("map", m), "type": slug(map_type_label(settings, m["type"])),
                        "text": normalize(" ".join([m["name"], m["id"], m["type"], m["format"], *m["aliases"], *m["tags"]]))})
    for r in model["results"]:
        entries.append({"kind": "Result", "id": r["id"], "name": r["title"], "detail": r.get("format") or "", "status": "",
                        "href": "catalogue/all/#" + anchor("result", r["id"]),
                        "text": normalize(" ".join([r["title"], r["id"], r.get("format") or "", r["map"], r["verification"]]))})
    for f in model["families"]:
        entries.append({"kind": "Family", "id": f["id"], "name": f["name"],
                        "detail": f'{f["classes"]:,} classes' if f["classes"] else "", "status": STATUSES[f["status"]][1],
                        "href": f"catalogue/families/{f['slug']}/", "tags": f["tags"],
                        "text": normalize(" ".join([f["name"], f["id"], *f["tags"], f["summary"]]))})
    for p in model["references"]:
        entries.append({"kind": "Reference", "id": p["id"], "name": p["title"], "detail": p["id"], "status": "",
                        "href": "catalogue/all/#" + anchor("reference", p["id"]),
                        "text": normalize(" ".join([p["title"], p["id"], p["authors"], p["year"]]))})
    groups = {"family": {slug(c["title"]): {"title": c["title"], "tags": c["tags"]} for c in settings["categories"]},
              "type": {slug(label): {"title": label} for label in sorted({map_type_label(settings, m["type"]) for m in model["maps"]})}}
    data = json.dumps(entries, ensure_ascii=False).replace("</", "<\\/")
    return f"window.SEARCH_INDEX = {data};\nwindow.SEARCH_GROUPS = {json.dumps(groups, ensure_ascii=False)};\n"


def search_page(preview):
    """Full search results, and every member of a family, for the links on the catalogue page."""
    body = """<section class="hero">
<h1>Search</h1>
<form class="search" action="./" method="get" role="search">
<label class="sr-only" for="q">Search the catalogue</label>
<input id="q" name="q" type="search" placeholder="Search algebras, maps, IDs such as P000002, or formats such as 4×4×4" autocomplete="off">
<button type="submit">Search</button>
</form>
<noscript><p class="lede">Search needs JavaScript. Every entry is listed on <a href="../all/">All entries</a>.</p></noscript>
<div id="search-results" class="search-results full" hidden></div>
</section>
<script src="../../assets/search-index.js"></script>
<script src="../../assets/search.js"></script>"""
    return page("Search", body, None, preview, root="../../")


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
    # Keep the full viewer in preview and use lightweight program pages for other release circuits.
    quaternion = any(m["id"] == "M000001" for m in maps)
    manifest = []
    snapshot = None
    if quaternion:
        snapshot = json.loads(quaternion_cards.SNAPSHOT.read_text(encoding="utf-8"))
    if not release or (quaternion and circuit_tool and (circuit_tool / "circuit_graph.py").is_file()):
        keys = list(snapshot["circuits"]) if release else None
        circuit_documents, manifest = circuit_pages.build(circuit_tool, database, out, math, keys)
        documents.update(circuit_documents)
    data["circuit_sections"] = circuit_pages.map_sections([item for item in manifest if item["map"] != "M000001"])
    if quaternion:
        data["circuit_sections"]["M000001"] = quaternion_cards.section(database, documents, manifest, snapshot)
    algorithms.publish(out, database, documents, maps, objects, records(database, "algorithm"),
                       records(database, "circuit", with_paths=True), snapshot)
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
        (out / path).parent.mkdir(parents=True, exist_ok=True)
        (out / path).write_text(text, encoding="utf-8")


def home_page():
    """A placeholder for the home page, which the logo and name in the header lead to."""
    sections = [("catalogue/", "Catalogue", "Algebras, the maps they define, and the bounds on their complexity."),
                ("results/", "Results", "Every result by date, with its proof."),
                ("graphs/", "Proof graphs", "The statements of the Lean proofs and how they depend on each other."),
                ("algorithms/", "Algorithms", "Search algorithms and circuits by map, object, or operation count."),
                ("resources/", "Resources", ""), ("about/", "About", "")]
    items = "".join(f'<li><a href="{href}">{label}</a>{f"<p>{text}</p>" if text else ""}</li>' for href, label, text in sections)
    body = (f'<section class="hero"><h1>Open TANUKI</h1><p class="lede">The complexity of multilinear and polynomial '
            f'maps.</p></section><ul class="all-list">{items}</ul>')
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
    (out / name).mkdir(parents=True, exist_ok=True)
    (out / name / "index.html").write_text(text, encoding="utf-8")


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
    objects, maps = records(database, "object"), records(database, "map")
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
    extra = {}
    if preview:
        add_preview(model, read_yaml(ROOT / "preview/sample.yml"))
        extra = read_yaml(ROOT / "preview/quaternions.yml")
        add_preview_records(model, extra)
        add_algebra_search(model, read_yaml(ROOT / "preview/algebra-search.yml"))
    out = args.output
    (out / "assets").mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(home_page(), encoding="utf-8")
    write_page(out, "catalogue", catalogue_page(model, settings, preview))
    write_page(out, "catalogue/all", all_page(model, preview))
    write_page(out, "graphs", graphs_page(args.graphs.resolve(), preview))
    link_graphs(args.graphs.resolve(), out / "graphs")
    write_record_pages(database, settings, out, extra, args.graphs.resolve(), objects, maps, result_records,
                       verifications, verified_theorems, release, args.circuit_graph.resolve())
    (out / "assets/search-index.js").write_text(search_index(model, settings), encoding="utf-8")
    write_page(out, "catalogue/search", search_page(preview))
    for title in ("Resources", "About"):
        write_page(out, title.lower(), page(title, f'<section class="hero"><h1>{title}</h1></section>', title.lower(), False, root="../"))
    for name in ("results.js", "algorithms.js", "quaternion-cards.js", "site.css", "search.js", "census.js", "opentanuki.png", "open-tanuki-celestial-atlas.svg"):
        shutil.copyfile(ROOT / "assets" / name, out / "assets" / name)
    shutil.copytree(ROOT / "assets/fonts", out / "assets/fonts", dirs_exist_ok=True)
    print(f"Built {out} with {len(model['objects'])} objects, {len(model['maps'])} maps, and {len(model['results'])} results")


if __name__ == "__main__":
    main()
