# Open TANUKI Website

This repository contains the source for [opentanuki.com](https://opentanuki.com/).

## Licensing

Open TANUKI uses two licenses.

- **[Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE-CONTENT)** covers original prose, artwork, and mathematical content, including articles, illustrations, diagrams, proofs, tables, and curated mathematical records, to the extent protected by copyright or database rights.
- **[MIT](LICENSE)** covers the technical implementation, including source code, code examples, scripts, stylesheets, schemas, templates, build tools, and configuration.

In files that combine both, the prose, artwork, and mathematical content remain under CC BY 4.0 and the code remains under MIT. For example, a chart's artwork and explanatory text use CC BY 4.0, while the code that renders it uses MIT.

When reusing CC BY 4.0 material, credit Open TANUKI and the identified creators, retain supplied notices, link to the [source](https://opentanuki.com/) and [license](https://creativecommons.org/licenses/by/4.0/), and indicate any changes. Third-party materials retain their own licenses and attribution requirements.

## Catalogue

Family and map type groups are ordered by entry count, with alphabetical ties.
Recent additions shows the first five object and map pages in catalogue search order.
The build reads the database Git history once for both types of page. Dates use the
original addition time in UTC, following detected renames. Pages added together use
descending numeric ID. Archives and shallow clones use that ID order without dates.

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

Circuit pages use the same metrics and badges above Program. For registered native Python
implementations the panel includes an install command and an `opentanuki_kernels.apply`
example. Measured examples pin the source revision of that individual record.

### Automatic measurement imports

The [measurement workflow](.github/workflows/measurements.yml) checks the private
kernels repository hourly and on manual dispatch. Set the Actions secret
`KERNELS_ACTIONS_READ` to a fine-grained token restricted to `opentanuki/kernels`
with Actions read permission. The website's own workflow token commits the changes.
The kernels repository needs no write access here. To run the same consumer locally,
authenticate GitHub CLI with access to the kernel artifacts and run
`python tools/sync_benchmarks.py` with PyYAML installed.

Only the Linux x86-64 result shards from completed main-branch benchmark runs are
eligible. Each carries compact timing and stability data for the same implementations
and revision. Successful pairs survive unrelated platform failures. Reference results
use AVX2, float64, row layout, batch 4096 and the CI stability corpus. Hosted timing
can be noisy for close results.

The importer processes up to 12 runs in order and tracks retries over the most
recent 32 run numbers. It commits the cursor and all measured records together.
An interrupted job or rejected push leaves the previous commit intact for retry.
No database checkout, unrelated platform, raw sample archive or full site generation
is needed. The next static site build reads the new records for the directory,
map cards and circuit panels. Deployment is separate from importing measurements.

New records challenge the two incumbents. A changed score that displaces its own
incumbent triggers one repair limited to that map. Incompatible results are staged
separately until a whole comparable cohort can replace the live measurements.
Reimport a complete map explicitly after a withdrawal or expired artifact.

### Submit a measurement manually

Use a timing report and a stability report from the same clean
[kernels](https://github.com/opentanuki/kernels) checkout. For each new implementation
in a completed benchmark job, run this command from the website checkout. Set `SLUG` to
the implementation directory name, `REV` to the full kernels commit and `TIMING` and
`STABILITY` to the two JSON report paths for the map.

```sh
python tools/measurements.py ../kernels "$REV" "$TIMING" "$STABILITY" --candidate "$SLUG"
```

The importer infers the slug for a single-implementation timing report. For a selected
candidate it opens exactly one implementation manifest. Use single-implementation reports
to bound report parsing as well. The automated job reads the compact report directly. This command also accepts full local reports.

Commit the changes under `content/measurements/M…/` together. Each circuit or standalone
algorithm has one file named by its catalogue ID. The map's `profile.json` contains the
benchmark conditions, direct baseline and two winner IDs in `leaders`.

- `fastest` minimizes the unrounded median nanoseconds per evaluation at the reference batch.
- `most_accurate` minimizes the maximum observed relative Euclidean error across test
  groups for the selected precision and backend. Zero reference outputs are excluded.
  Missing error data cannot win this badge.

Each new submission reads the profile and at most two incumbent records, sharing a read if
both IDs match. A strict improvement changes only the corresponding ID. Ties keep the
incumbent. Local writers take a per-map lock. For concurrent publishing jobs, submit
against the latest branch head and rerun the command after a conflicting push.
Static builds read the saved winners and render the cards without recomputing either
minimum. Changing a display batch, sorting or filtering leaves the badges unchanged.

### Initialize or refresh a whole map

Use a complete run for the first bulk import, a changed benchmark protocol, removal
of an incumbent or a correction to existing measurements. Set `MAP` to the map directory
name. With the native benchmark executable built and the extension installed, run
the following from the kernels checkout.

```sh
python benchmarks/run.py --exe build/ot_bench --map "$MAP" \
  --batch 1 17 4096 --blocks 12 --ms 10 --json timings.json --markdown timings.md
python -m stability --map "$MAP" --output accuracy.json --samples 512
```

From the website checkout, replace only this map's measurements and rebuild.

```sh
python tools/measurements.py ../kernels "$(git -C ../kernels rev-parse HEAD)" \
  ../kernels/timings.json ../kernels/accuracy.json --replace-map
python tools/build.py --database ../database
```

Use `--backend`, `--dtype`, `--layout` and `--batch` to override the default AVX2,
float64, rows and largest complete batch. Use `--direct SLUG` for a differently named
baseline when importing it. A bulk import breaks exact ties by catalogue ID.
The importer rejects incompatible profiles. Speedup requires a direct baseline at
the same dimensions and batch. Unmeasured cards show arithmetic counts or the method.
