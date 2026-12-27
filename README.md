# Open TANUKI Website

This repository contains the source for [opentanuki.com](https://opentanuki.com/).

## Licensing

Open TANUKI uses two licenses.

- **[Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE-CONTENT)** covers original prose, artwork, and mathematical content, including articles, illustrations, diagrams, proofs, tables, and curated mathematical records, to the extent protected by copyright or database rights.
- **[MIT](LICENSE)** covers the technical implementation, including source code, code examples, scripts, stylesheets, schemas, templates, build tools, and configuration.

In files that combine both, the prose, artwork, and mathematical content remain under CC BY 4.0 and the code remains under MIT. For example, a chart's artwork and explanatory text use CC BY 4.0, while the code that renders it uses MIT.

When reusing CC BY 4.0 material, credit Open TANUKI and the identified creators, retain supplied notices, link to the [source](https://opentanuki.com/) and [license](https://creativecommons.org/licenses/by/4.0/), and indicate any changes. Third-party materials retain their own licenses and attribution requirements.

## Results

Run `python tools/build.py --database ../database` to refresh the preview from a local database checkout.
Open `public/results/index.html` to browse the records. The build reads the same results as the map pages,
excludes sample entries and applies the same Lean filter with `--release`.
Search and pagination run locally. Use `--graphs` to point to a proof-graphs checkout.

The tensor nonadditivity frontier at `results/tensor-nonadditivity/` is drawn by `tools/frontier.py` from the
question record `QM000001` and the theorem records that answer it, so its rank ranges, marks, and table all come
from the database. Under `--release` it uses only the theorems whose evidence cites a finished Lean proof.

Dates show when each record first entered the database according to its Git history (UTC).
Ties use descending result ID. A shallow checkout or an archive uses IDs alone.

Under `result_origins` in `site.yml`, set a result ID to `original` to highlight a first publication
on Open TANUKI, or `literature` for a previously published result. Otherwise a scholarly source
cited as proof or source earns the literature label. Unclassified records stay neutral.

## Algorithms and circuits

Run `python tools/build.py --database ../database` to generate the map articles, the
directory at `public/algorithms/` and the detail pages. New maps require only database
records. The build uses the database's circuit parser, Node and the same KaTeX installation
as the articles. Run `python -m unittest discover -s tests` to check the directory and cards.

`tools/algorithms.py` joins maps, objects, algorithms, circuits, implementations and optional
measurements by ID. Each circuit gets one entry. Algorithms without a circuit get their own
entry. Maps with no entries omit the section. The directory and encyclopedia use the same
renderer and default order in `assets/algorithm-cards.js`. Node renders the cards into each
static article at build time. The directory loads a data index and renders only the visible
page. The optional circuit-graph checkout supplies viewers for every circuit in preview and
measured circuits in release. Other circuits get a page showing the algorithm and program.

Search by name, alias or ID, or combine a map with counts such as `28 ops` or `8 products`.
An exact map name restricts results to that map. Within a map, direct comes first, followed
by measured time and then operation count. Operation totals count products, additions,
subtractions, fixed scalings, quotients and reciprocals. Sign changes are free and a fused
multiply-add counts as two operations. Python examples use the proposed package interface.

### Import measurements

Build the native benchmark executable and install the extension from the same clean
[kernels](https://github.com/opentanuki/kernels) checkout. Set `MAP` to the kernel directory
name and run the following from that checkout.

```sh
python benchmarks/run.py --exe build/ot_bench --map "$MAP" \
  --batch 1 17 4096 --blocks 12 --ms 10 --json timings.json --markdown timings.md
python -m stability --map "$MAP" --output accuracy.json --samples 512
```

From the website checkout, import the reports and rebuild.

```sh
python tools/measurements.py ../kernels "$(git -C ../kernels rev-parse HEAD)" \
  ../kernels/timings.json ../kernels/accuracy.json
python tools/build.py --database ../database
```

The importer writes one JSON file per map under `content/measurements/`. Commit the snapshot
alongside the site. Builds discover these files automatically and need no native benchmark
runner. Use `--backend`, `--dtype`, `--layout` and `--batch` to override the default AVX2,
float64, rows and largest complete batch. The importer retains other complete batches too.
Use `--direct SLUG` if the direct implementation has a different name. Without a direct
baseline the cards omit speedup. Each ratio uses the same map, dimensions, batch and profile.
The error is the largest relative Euclidean error over all test groups for that precision
with zero reference outputs excluded. Cards without a timing show arithmetic counts or
the algorithm's method.
