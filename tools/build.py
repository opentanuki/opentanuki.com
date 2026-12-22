#!/usr/bin/env python3
"""Build the Open TANUKI catalogue pages from the database records."""

import argparse
from collections import Counter, defaultdict
import csv
import gzip
from html import escape
import json
from pathlib import Path
import re
import shutil

import yaml

from layout import STATUSES, dot, page, preview_mark, status_bar
import pages

ROOT = Path(__file__).resolve().parents[1]
VERIFICATION = {"lean": "Lean-verified", "sat": "SAT-certified", "literature": "Published", "written": "Written proof"}


def read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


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
        q, d = census["field"], family["dimension"]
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
        counts = Counter((row[tr], row[br] if br is not None else "") for row in rows)
        laws = sum(int(row[orbit]) for row in rows) if orbit is not None else None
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
    sizes = [dimensions.get(space["object"]) for space in [*map_record["inputs"], map_record["output"]]]
    if any(not isinstance(size, int) for size in sizes):
        return ""
    if map_record["kind"] == "polynomial":
        return f"{'×'.join(map(str, sizes[:-1]))} → {sizes[-1]}"
    return "×".join(map(str, sizes))


def load_database(database):
    """Objects, maps, results, and references from the catalogue, in the page's own terms."""
    model = {"objects": [], "maps": [], "results": [], "references": [], "families": []}
    objects = records(database, "object")
    dimensions = {o["id"]: o.get("dimension") for o in objects}
    results = records(database, "result")
    accepted = defaultdict(list)
    for result in results:
        if result.get("status") == "established" and result.get("review", {}).get("status") == "accepted":
            accepted[result["map"]].append(result)
    maps = records(database, "map")
    for o in objects:
        own = [m["id"] for m in maps if any(s["object"] == o["id"] for s in [*m["inputs"], m["output"]])]
        derived = "unassessed" if any(accepted[m] for m in own) else "nothing-known"
        model["objects"].append({
            "id": o["id"], "slug": o["slug"], "name": o["name"], "symbol": o.get("symbol", ""), "summary": o.get("summary", ""),
            "dimension": str(o.get("dimension", "")), "aliases": o.get("aliases", []), "tags": o.get("tags", []),
            "status": o.get("complexity_assessment", {}).get("status", derived), "preview": False})
    for m in maps:
        objects_used = [s["object"] for s in [*m["inputs"], m["output"]]]
        derived = "unassessed" if accepted[m["id"]] else "nothing-known"
        model["maps"].append({
            "id": m["id"], "slug": m["slug"], "name": m["name"], "object": objects_used[0],
            "type": m.get("operation") or m["definition"].get("operation", "other"),
            "format": tensor_format(m, dimensions), "aliases": m.get("aliases", []), "tags": m.get("tags", []),
            "status": m.get("complexity_assessment", {}).get("status", derived), "preview": False})
    for r in results:
        model["results"].append({
            "id": r["id"], "title": r.get("statement", r["id"]).split("\n")[0], "map": r["map"], "format": "",
            "date": None, "exact": r["relation"] == "exact", "verification": "literature", "preview": False})
    for f in records(database, "family"):
        classes = sum(c["members"] for c in f.get("censuses", []))
        model["families"].append({
            "id": f["id"], "slug": f["slug"], "name": f["name"], "summary": f["summary"], "tags": f.get("tags", []),
            "classes": classes, "status": "well-understood" if classes else "unassessed", "preview": False})
    for p in records(database, "reference"):
        authors = ", ".join(f'{a.get("given", "")} {a.get("family", "")}'.strip() for a in p.get("authors", []))
        model["references"].append({"id": p["id"], "title": p["title"], "authors": authors,
                                    "year": str(p.get("date", p.get("year", "")))[:4], "preview": False})
    return model


def add_preview(model, sample):
    """Merge the preview data, deriving placeholder colors from its results."""
    by_map = defaultdict(list)
    for r in sample["results"]:
        by_map[r["map"]].append(r)

    def derived(results):
        exact = any(r["exact"] for r in results)
        bounds = any(not r["exact"] for r in results)
        if not results:
            return "nothing-known"
        return "well-understood" if exact and not bounds else "significant-progress" if exact else "little-known"

    maps_of = defaultdict(list)
    for m in sample["maps"]:
        maps_of[m["object"]].append(m["id"])
        model["maps"].append({**m, "aliases": m.get("aliases", []), "tags": m.get("tags", []),
                              "status": derived(by_map[m["id"]]), "preview": True})
    for o in sample["objects"]:
        own = [r for m in maps_of[o["id"]] for r in by_map[m]]
        model["objects"].append({**o, "status": derived(own), "preview": True})
    for r in sample["results"]:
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
    for number, row in enumerate(rows, 1):
        properties = json.loads(row["properties"] or "[]")
        if "Scope: enumerated family member" in properties or row["algebra_name"] in settings.get("censused", []):
            continue
        kind = properties[1] if len(properties) > 1 else ""
        field = next((p.removeprefix("Base field ") for p in properties if p.startswith("Base field ")), "")
        lower, upper = row["tr_lower"], row["tr_upper"]
        if row["tr_known"] == "true":
            status, rank = "well-understood", f"tensor rank {lower}"
        elif lower or upper:
            status, rank = "significant-progress", f"tensor rank between {lower} and {upper}"
        else:
            status, rank = "little-known", "tensor rank unknown"
        model["objects"].append({
            "id": f"S{number:06d}", "name": row["algebra_name"], "symbol": "", "dimension": row["dimension"],
            "summary": f"{kind} over {field}, {rank}." if field else f"{kind}, {rank}.",
            "aliases": [], "tags": [family.get(kind, "other")], "status": status, "preview": True})
    return len(rows)


def href(kind, record):
    """The page of a catalogue record, or its entry on the all-entries page."""
    folder = {"algebra": "objects", "map": "maps"}.get(kind)
    if folder and record.get("slug") and (not record["preview"] or record.get("page")):
        return f"{folder}/{record['slug']}/"
    return "all.html#" + anchor(kind, record["id"])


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
    return f'<li class="show-all"><a href="search.html?{query}">Show all {count:,}</a></li>'


def family_meta(family):
    """The size of a census family, or that a family only groups other families and algebras."""
    return f'{family["classes"]:,} classes' if family["classes"] else "family"


def catalogue_page(model, settings, preview):
    objects, maps, results = model["objects"], model["maps"], model["results"]
    maps_by_object = defaultdict(list)
    for m in maps:
        maps_by_object[m["object"]].append(m)
    censuses = [f for f in model["families"] if f["classes"]]
    stats = (f'{len(objects):,} algebras · {sum(f["classes"] for f in censuses):,} classified small algebras in {len(censuses)} censuses · '
             f'{len(maps):,} maps · {sum(r["exact"] for r in results):,} exact results · '
             f'{sum(r["verification"] == "lean" for r in results):,} Lean-verified')

    families = []
    for category in settings["categories"]:
        members = sorted((o for o in [*model["families"], *objects] if set(o["tags"]) & set(category["tags"])),
                         key=lambda o: (not o.get("classes"), o["name"]))
        rows = "".join(
            (f'<li>{dot(o["status"])}<a href="families/{o["slug"]}/">{escape(o["name"])}</a>'
             f'<span class="entry-meta">{family_meta(o)}</span></li>' if "classes" in o else
             f'<li>{dot(o["status"])}<a href="{href("algebra", o)}">{escape(o["name"])}</a>{preview_mark(o)}'
             f'<span class="entry-symbol">{escape(o["symbol"])}</span>'
             f'<span class="entry-meta">{len(maps_by_object[o["id"]])} map{"" if len(maps_by_object[o["id"]]) == 1 else "s"}</span></li>')
            for o in members[:CARD_ENTRIES]) + show_all(len(members), f"family={slug(category['title'])}")
        body = f'<ul class="entry-list">{rows}</ul>' if members else '<p class="empty">No entries yet.</p>'
        families.append(f'<details class="family"><summary><span class="family-title">{escape(category["title"])}</span>'
                        f'<span class="family-count">{len(members):,}</span>{status_bar([o["status"] for o in members])}</summary>{body}</details>')

    types = defaultdict(list)
    for m in maps:
        types[map_type_label(settings, m["type"])].append(m)
    type_boxes = "".join(
        f'<details class="family"><summary><span class="family-title">{escape(label)}</span><span class="family-count">{len(group):,}</span>'
        f'{status_bar([m["status"] for m in group])}</summary><ul class="entry-list">'
        + "".join(f'<li>{dot(m["status"])}<a href="{href("map", m)}">{escape(m["name"])}</a>{preview_mark(m)}'
                  f'<span class="entry-meta">{escape(m["format"])}</span></li>' for m in sorted(group, key=lambda m: m["name"])[:CARD_ENTRIES])
        + show_all(len(group), f"type={slug(label)}") + "</ul></details>" for label, group in sorted(types.items()))

    recent = sorted((r for r in results if r.get("date")), key=lambda r: (r["date"], r["title"]), reverse=True)[:8]
    recent_rows = "".join(
        f'<li><time datetime="{r["date"]}">{r["date"]}</time><a href="all.html#{anchor("result", r["id"])}">{escape(r["title"])}</a>{preview_mark(r)}'
        f'<span class="badges">{verification_badge(r)}</span></li>' for r in recent)

    legend = "".join(f'<li>{dot(s)}{label}</li>' for s, (label, _) in STATUSES.items())
    body = f"""<section class="hero">
<h1>Catalogue</h1>
<p class="lede">What is known about computing multilinear and polynomial maps: algebras, the maps they define, and the bounds on their complexity.</p>
<form class="search" action="search.html" method="get" role="search">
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
<ul class="recent-list">{recent_rows}</ul>
</section>
<script src="assets/search-index.js"></script>
<script src="assets/search.js"></script>"""
    return page("Catalogue", body, "catalogue", preview)


def verification_badge(result):
    label = VERIFICATION.get(result["verification"], result["verification"])
    badge = f'<span class="badge {result["verification"]}">{label}</span>'
    if result.get("proof"):
        return f'<a class="badge {result["verification"]}" href="{escape(result["proof"])}">{label} · proof graph</a>'
    return badge


def all_page(model, preview):
    """Every entry on one page, which the search form falls back to without JavaScript."""
    objects = {o["id"]: o for o in model["objects"]}
    maps = {m["id"]: m for m in model["maps"]}
    rows = {
        "Algebras": [(anchor("algebra", o["id"]), o, f'{dot(o["status"])}<strong>{escape(o["name"])}</strong>{preview_mark(o)}'
                      f'<span class="entry-symbol">{escape(o["symbol"])}</span><span class="entry-meta">dimension {escape(o["dimension"])}</span>'
                      f'<p>{escape(o["summary"])}</p>') for o in sorted(model["objects"], key=lambda o: o["name"])],
        "Maps": [(anchor("map", m["id"]), m, f'{dot(m["status"])}<strong>{escape(m["name"])}</strong>{preview_mark(m)}'
                  f'<span class="entry-meta">{escape(m["format"])}</span>'
                  f'<p>On {escape(objects[m["object"]]["name"]) if m["object"] in objects else escape(m["object"])}</p>')
                 for m in sorted(model["maps"], key=lambda m: m["name"])],
        "Results": [(anchor("result", r["id"]), r, f'<strong>{escape(r["title"])}</strong>{preview_mark(r)}'
                     f'<span class="entry-meta">{escape(r.get("format") or "")}{" · " + r["date"] if r.get("date") else ""}</span>'
                     f'<p>{escape(maps[r["map"]]["name"]) if r["map"] in maps else ""} <span class="badges">{verification_badge(r)}</span></p>')
                    for r in sorted(model["results"], key=lambda r: r["title"])],
        "References": [(anchor("reference", p["id"]), p, f'<strong>{escape(p["title"])}</strong>'
                        f'<span class="entry-meta">{escape(p["id"])}</span><p>{escape(p["authors"])} {escape(p["year"])}</p>')
                       for p in model["references"]],
    }
    sections = "".join(
        f'<section class="block"><h2>{kind} ({len(entries)})</h2><ul class="all-list">'
        + "".join(f'<li id="{key}">{content}</li>' for key, _, content in entries) + "</ul></section>"
        for kind, entries in rows.items())
    body = (f'<section class="hero"><h1>All entries</h1><p class="lede">Every algebra, map, result, and reference in the catalogue. '
            f'Use your browser\'s find command to search this page.</p></section>{sections}')
    return page("All entries", body, "all", preview)


def search_index(model, settings):
    """Entries for the client-side search, each with the text that a query can match."""
    def normalize(text):
        text = str(text).lower()
        return re.sub(r"\s*[×x*]\s*", "×", text)

    entries = []
    for o in model["objects"]:
        entries.append({"kind": "Algebra", "id": o["id"], "name": o["name"], "detail": o["symbol"], "status": STATUSES[o["status"]][1],
                        "href": href("algebra", o), "tags": o["tags"],
                        "text": normalize(" ".join([o["name"], o["id"], o["symbol"], *o["aliases"], *o["tags"], o["summary"]]))})
    for m in model["maps"]:
        entries.append({"kind": "Map", "id": m["id"], "name": m["name"], "detail": m["format"], "status": STATUSES[m["status"]][1],
                        "href": href("map", m), "type": slug(map_type_label(settings, m["type"])),
                        "text": normalize(" ".join([m["name"], m["id"], m["type"], m["format"], *m["aliases"], *m["tags"]]))})
    for r in model["results"]:
        entries.append({"kind": "Result", "id": r["id"], "name": r["title"], "detail": r.get("format") or "", "status": "",
                        "href": "all.html#" + anchor("result", r["id"]),
                        "text": normalize(" ".join([r["title"], r["id"], r.get("format") or "", r["map"], r["verification"]]))})
    for f in model["families"]:
        entries.append({"kind": "Family", "id": f["id"], "name": f["name"],
                        "detail": f'{f["classes"]:,} classes' if f["classes"] else "", "status": STATUSES[f["status"]][1],
                        "href": f"families/{f['slug']}/", "tags": f["tags"],
                        "text": normalize(" ".join([f["name"], f["id"], *f["tags"], f["summary"]]))})
    for p in model["references"]:
        entries.append({"kind": "Reference", "id": p["id"], "name": p["title"], "detail": p["id"], "status": "",
                        "href": "all.html#" + anchor("reference", p["id"]),
                        "text": normalize(" ".join([p["title"], p["id"], p["authors"], p["year"]]))})
    groups = {"family": {slug(c["title"]): {"title": c["title"], "tags": c["tags"]} for c in settings["categories"]},
              "type": {slug(label): {"title": label} for label in sorted({map_type_label(settings, m["type"]) for m in model["maps"]})}}
    data = json.dumps(entries, ensure_ascii=False).replace("</", "<\\/")
    return f"window.SEARCH_INDEX = {data};\nwindow.SEARCH_GROUPS = {json.dumps(groups, ensure_ascii=False)};\n"


def search_page(preview):
    """Full search results, and every member of a family, for the links on the catalogue page."""
    body = """<section class="hero">
<h1>Search</h1>
<form class="search" action="search.html" method="get" role="search">
<label class="sr-only" for="q">Search the catalogue</label>
<input id="q" name="q" type="search" placeholder="Search algebras, maps, IDs such as P000002, or formats such as 4×4×4" autocomplete="off">
<button type="submit">Search</button>
</form>
<noscript><p class="lede">Search needs JavaScript. Every entry is listed on <a href="all.html">All entries</a>.</p></noscript>
<div id="search-results" class="search-results full" hidden></div>
</section>
<script src="assets/search-index.js"></script>
<script src="assets/search.js"></script>"""
    return page("Search", body, None, preview)


def content_for(kind):
    """Page content files, keyed by the record they describe."""
    files = sorted((ROOT / "content" / kind).glob("*.yml"))
    return {data["record"]: data for data in map(read_yaml, files)}


def write_record_pages(database, settings, out, extra):
    """An article for every object and map in the catalogue, with formulas typeset by KaTeX.

    extra holds previewed maps, complexity entries, notes, and references, which are empty without the preview."""
    data = {"objects": records(database, "object"), "families": records(database, "family"),
            "maps": records(database, "map") + [{**m, "preview": True} for m in extra.get("maps", [])],
            "results": records(database, "result"), "domains": {d["id"]: d for d in records(database, "domain")},
            "complexity": extra.get("complexity", {}), "models": extra.get("models", {}), "notes": extra.get("notes", {}),
            "references": extra.get("references", {})}
    object_content, map_content = content_for("objects"), content_for("maps")
    math = pages.MathML()
    documents = {}
    for o in data["objects"]:
        documents[f"objects/{o['slug']}/index.html"] = pages.object_page(o, object_content.get(o["id"], {}), data, settings, math)
    for m in data["maps"]:
        owner = pages.algebra_of(m)
        documents[f"maps/{m['slug']}/index.html"] = pages.map_page(
            m, map_content.get(m["id"], {}), object_content.get(owner, {}), data, settings, math)
    for f, path in records(database, "family", with_paths=True):
        stats = publish_census(f, path, out) if f.get("censuses") else []
        documents[f"families/{f['slug']}/index.html"] = pages.family_page(f, data, stats, math)
    for path, text in math.finish(documents).items():
        (out / path).parent.mkdir(parents=True, exist_ok=True)
        (out / path).write_text(text, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=ROOT.parent / "database", help="checkout of the database repository")
    parser.add_argument("--output", type=Path, default=ROOT / "public", help="directory for the built site")
    parser.add_argument("--no-preview", action="store_true", help="leave out the preview data")
    args = parser.parse_args()
    settings = read_yaml(ROOT / "site.yml")
    model = load_database(args.database.resolve())
    preview = not args.no_preview
    extra = {}
    if preview:
        add_preview(model, read_yaml(ROOT / "preview/sample.yml"))
        extra = read_yaml(ROOT / "preview/quaternions.yml")
        add_preview_records(model, extra)
        add_algebra_search(model, read_yaml(ROOT / "preview/algebra-search.yml"))
    out = args.output
    (out / "assets").mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(catalogue_page(model, settings, preview), encoding="utf-8")
    (out / "all.html").write_text(all_page(model, preview), encoding="utf-8")
    write_record_pages(args.database.resolve(), settings, out, extra)
    (out / "assets/search-index.js").write_text(search_index(model, settings), encoding="utf-8")
    (out / "search.html").write_text(search_page(preview), encoding="utf-8")
    for name in ("site.css", "search.js", "census.js", "opentanuki.png", "star-chart.jpg"):
        shutil.copyfile(ROOT / "assets" / name, out / "assets" / name)
    shutil.copytree(ROOT / "assets/fonts", out / "assets/fonts", dirs_exist_ok=True)
    print(f"Built {out} with {len(model['objects'])} algebras, {len(model['maps'])} maps, and {len(model['results'])} results")


if __name__ == "__main__":
    main()
