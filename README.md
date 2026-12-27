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

## Quaternion multiplication cards

The map page uses a checked-in snapshot from [kernels](https://github.com/opentanuki/kernels).
The website build needs no native benchmark runner. The direct circuit comes first, followed by
the other circuits in ascending order of unrounded median time. Speedup divides the compiled
direct time by the circuit time for the same 4,096 pairs of double-precision inputs in row
layout on AVX2. Error is the largest observed relative Euclidean error across the double-precision
test groups with nonzero reference output. Operation counts use the database's exact
straight-line cost (MOD000009), including multiplications by constants.

To refresh the snapshot, build the benchmark executable and install the Python extension
from the same clean kernels checkout. Run these commands from that checkout.

```sh
python benchmarks/run.py --exe build/ot_bench --map quaternion-multiplication \
  --batch 1 17 4096 --blocks 12 --ms 10 --json timings.json --markdown timings.md
python -m stability --map quaternion-multiplication --output accuracy.json --samples 512
```

Then run the importer and tests from the website checkout.

```sh
python tools/quaternion_cards.py ../kernels "$(git -C ../kernels rev-parse HEAD)" \
  ../kernels/timings.json ../kernels/accuracy.json
python -m unittest discover -s tests
```

Release builds use the full circuit viewer when the circuit-graph checkout is available.
Otherwise each measured circuit links to its program from the database.

## Algorithms and circuits

The build writes the directory to `public/algorithms/` and the local search index to
`public/assets/algorithms-index.js`. Each circuit appears once, with its algorithm ID
included in the search. Algorithms without a circuit have a separate entry. The directory
reuses the circuit viewer when available and otherwise generates a program page.

Search by name, alias or ID, or combine a map with a count such as
`quaternion multiplication 28 ops` or `quaternion multiplication 8 products`.
An exact map name restricts the results to that map. The default order puts maps with
measurements first, then sorts by map, direct method first, measured time and operation count.
The page preserves query, page size, sorting and benchmark batch in its URL.

Operation totals count products, additions, subtractions, fixed scalings, quotients and
reciprocals. Sign changes are free and a fused multiply-add counts as two operations.
The timing selector includes only batches with a measurement for every compared circuit.
