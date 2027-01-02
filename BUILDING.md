# Building the Open TANUKI website

The website opentanuki.com is a static site built from the [Open TANUKI
database](https://github.com/opentanuki/database), and the kernel measurements
on its pages come from the continuous integration of the
[kernels](https://github.com/opentanuki/kernels). This page explains how to
build the site, how the build decides what a page shows and in which order, and
how measurements reach the site automatically or by hand. The fields of the
records are defined in [Writing Open TANUKI
records](https://github.com/opentanuki/database/blob/main/docs/catalogue.md),
and the reports that the kernels export are described in the kernels'
[BUILDING.md](https://github.com/opentanuki/kernels/blob/main/BUILDING.md#website-measurements).

The page has four parts:

1. **Building the site.** One command reads the sibling checkouts and rewrites
   only the pages whose inputs changed, and the default build is the public
   site.
2. **What the Catalogue and Results pages show.** Both order their entries by
   when the records entered the database, which the build reads from Git
   history.
3. **Algorithms and circuits.** One directory lists every circuit and every
   algorithm without a circuit, in the same order as the map pages.
4. **Kernel measurements.** A scheduled workflow imports verified reports and
   keeps two leaders per map, and a command submits or replaces measurements by
   hand.

## Building the site

The build reads checkouts of the database, of the [proof
graphs](https://github.com/opentanuki/proof-graphs), and optionally of the
[circuit graph tool](https://github.com/opentanuki/circuit-graph), which it
expects beside this repository. It needs Python 3 with PyYAML and Node.js with
the packages of `package.json`, since KaTeX converts every formula to MathML
during the build and the pages ship no JavaScript for formulas. From the
repository root, these commands install KaTeX, build the site into `public/`,
and run the tests:

```sh
npm install
python tools/build.py --database ../database
python -m unittest discover -s tests
```

The build takes these options:

| Option | Effect |
| --- | --- |
| `--database`, `--graphs`, `--circuit-graph` | The checkouts to read, by default `../database`, `../proof-graphs`, and `../circuit-graph`. |
| `--api` | The local API publication used to check Python calls, by default `../api/public/v1`. |
| `--output` | The folder of the built site, `public/` by default. |
| `--release`, `--no-preview` | The public site, which is the default. |
| `--preview` | The public site together with the preview catalogue in `preview/`. |
| `--attestations` | A JSON file of verification receipts for research theorems, read by the public build. |

The public build shows only results whose proofs are checked in Lean, by the
rules of the database's `tools/publication.py`, which the API applies as well.
It counts a property or a theorem as verified only through a finished Lean
proof, a proof graph whose pages are built, or a checked receipt from
`--attestations`. The preview build skips this selection, so it shows every
record and adds the preview catalogue, which is useful for reviewing records
before their proofs are finished.

A build is incremental. Each step caches its output under `.cache/` by a digest
of its inputs and of the code that performs it, so a step reruns only when one
of them changes. The build then writes a file only when its bytes differ from
the last build's and removes the files that the last build wrote and this one
did not. A change to the database therefore touches only the pages that show the
changed records, while a change to a page template rewrites every page that the
template builds.

In a local build, proof graphs enter the site from the `build/` folder of the proof-graphs
checkout, where each graph's pages are built (see [Building Open TANUKI proof
graphs](https://github.com/opentanuki/proof-graphs/blob/main/BUILDING.md)). The
build links each built graph into `public/graphs/<slug>/` as a symbolic link,
lists every graph on the page `graphs/`, and links results and properties only
to graphs whose pages exist, so the graphs need building first and whatever
copies `public/` to the host must follow symbolic links.

## GitHub Pages

The [Publish Pages workflow](.github/workflows/pages.yml) deploys the public
release to <https://opentanuki.github.io/opentanuki.com/>. Keep links relative
to the current page so the same files work under this project path and at a
domain root. The release is public. The local `--preview` option includes
unverified material and is never used for Pages.

Edit [tools/home.py](tools/home.py) for the homepage, About and 404 pages. Put homepage images
under `assets/home/`. To try the change on an existing build, run
`python tools/home.py public`. The command updates these three pages and source
assets while preserving generated search indexes, circuit viewers and
catalogue pages. It needs only Python's standard library.

The 404 page uses absolute links because it can appear at any URL depth.
It defaults to the project URL on GitHub Actions and `/` locally. Set
`PAGES_BASE_URL` to override this for another deployment root.
Edit [manifesto.md](manifesto.md) to update the article at `manifesto/`.
The full build renders the Markdown and typesets the math with KaTeX.

A push to main with unchanged catalogue inputs downloads the last successful
Pages archive, applies that same update and publishes the complete site.
The job skips the database checkout, npm, KaTeX and catalogue generation.
The source key includes the shared layout, generator, algorithm card renderer,
content, configuration and package files. A changed key or an unavailable archive starts a release
build with the incremental caches. Generated files stay out of Git.

A scheduled check every six hours picks up new revisions of the database,
proof graphs and circuit viewer, including measurement imports committed
by the website workflow. The check skips unchanged deployments and renews
the 30-day archive after 14 days. To request a release build sooner, run
**Publish Pages** on main from the Actions tab.

The hosted build renders the interactive viewer from the Lean exports
committed to `proof-graphs`. To reproduce it locally, install Graphviz
(`dot`), run `npm ci` in the website checkout and use the viewer revision
pinned by the proof graphs.

```sh
git clone https://github.com/opentanuki/proof-graph.git ../proof-graph
git -C ../proof-graph checkout --detach "$(sed -n 's/^revision: //p' ../proof-graphs/proof-graph.yml)"
NODE_PATH="$PWD/node_modules" python tools/build.py --release --graph-viewer ../proof-graph
python -m http.server --directory public
```

Each graph must match its manifest and the pinned exporter. Rendering does
not recompile Lean or change the catalogue verification criteria. Each diagram
and its statement catalogue share one compressed data file. The browser
expands it with DecompressionStream. The diagram, statement panels and
Lean source links are also available as HTML without JavaScript. The
`--graph-summaries` flag is for local statement-only previews.

Circuit pages share the viewer script and stylesheet. When multiple circuits
have the same CSS for highlighting numbered operations without JavaScript,
the build writes those rules once under `assets/circuit-lines/`. Each page
keeps the selectors for its own named inputs, constants and outputs.

## What the Catalogue and Results pages show

The Catalogue page groups objects and families into the categories of
`site.yml`, where a category collects the records that carry one of its tags,
restricted to the kinds of structure that it lists or, when it lists none, to
algebras. The groups appear in decreasing order of the number of entries, with
ties in alphabetical order. Its section of recent additions shows the five
newest object and map pages, in the order of the site's search.

The age of a page comes from the history of the database. The build reads the
Git history of `objects/` and `maps/` once for both kinds of page, follows
renamed files back to the commit that added them, and dates each page by that
commit in UTC, while pages added in the same commit appear in descending order
of their numeric identifiers. A shallow clone or an archive has no usable
history, so the build orders its pages by identifier alone and shows no dates.

The results feed at `results/` lists the same results as the map pages, from the
same selection, and leaves out the maps of the preview catalogue. It dates each
result by the commit that added its file, again in UTC with ties in descending
order of identifier, and its search and pagination run in the browser. A result
can carry an origin label, which `result_origins` in `site.yml` sets: `original`
marks a result first published on Open TANUKI, and `literature` one published
before. A result without an entry receives `literature` when it cites a journal
article, a conference paper, a preprint, a book or a chapter of one, a thesis,
or a technical report as its proof or source, and every other result stays
unlabelled.

The results section also has research projects, pages built from question and
theorem records rather than from single results:

- The tensor nonadditivity frontier, drawn by `tools/frontier.py` from the
  question `QM000001` and the theorems that answer it, so that its rank ranges,
  marks, and table all come from the database.
- The exponent of matrix multiplication, drawn by `tools/exponent.py` from the
  question `QM000002`, with a step plot of the best upper bound over time.
- The tensor rank of 3x3 matrix multiplication, by `tools/matmul3x3.py`, and the
  bounds for the Cayley-Dickson algebras and their loop algebras, by
  `tools/cayley_dickson.py`, both tables of results.

The public build draws these pages from theorems and results with finished Lean
proofs only, like every other page.

## Algorithms and circuits

The directory at `algorithms/` and the circuit sections of the map pages come
from one join. `tools/algorithms.py` joins maps, objects, algorithms, circuits,
implementations, and measurements by identifier, giving one entry to each
circuit and one to each algorithm that has no circuit, and a map without entries
has no section. The directory and the map pages share the renderer and the
default order of `assets/algorithm-cards.js`, which Node runs at build time to
write the cards into each static page, while the directory loads a data index
and renders only the page of cards in view.

Within a map, the entries start with the direct method, followed by measured
time and then by operation count, with ties broken by identifier. Operation
counts follow the rules for [counting operations on
circuits](https://github.com/opentanuki/database/blob/main/docs/catalogue.md#counting-operations-on-circuits).
The directory's search matches names, aliases, and identifiers, takes counts
such as `28 ops` or `8 products`, and restricts the results to one map when the
query is exactly its name.

Each circuit has a page with its algorithm and its program. With the circuit
graph tool present, the preview build draws the graph of every circuit beside
its program, and the public build draws the graphs of measured circuits, while
every other circuit keeps a page with its program alone. A circuit's panel shows
its metrics and badges. Cards and panels show `ot.algorithm.get(algorithm=...)`
or `ot.algorithm.get(circuit=...)` only when the API lists an eligible kernel
for the default call. For a registered native implementation the panel also
shows an install command and an `opentanuki_kernels.apply` call.

## Kernel measurements

The measurements of a map live in `content/measurements/<map>/`, with one file
for each measured circuit or standalone algorithm, named by its identifier, and
a `profile.json` that records the benchmark conditions, the direct baseline, and
the two leaders under `leaders`. The leader `fastest` has the lowest unrounded
median time per evaluation at the reference batch, and `most_accurate` has the
lowest maximum observed relative Euclidean error across the test groups for the
selected precision and backend, excluding zero reference outputs, so that a
measurement without error data cannot win it. Builds read the saved leaders and
render the cards without recomputing either minimum, so changing the displayed
batch, the sorting, or a filter leaves the badges as they are.

### Automatic imports

The [measurement workflow](.github/workflows/measurements.yml) runs every hour
and on request, on the `main` branch only. It needs the Actions secret
`KERNELS_ACTIONS_READ`, a fine-grained token restricted to `opentanuki/kernels`
with read access to Actions, while the website's own workflow token commits the
imported records, so the kernels repository needs no access to this one. The job
checks out only `tools/` and `content/measurements/` and runs
`tools/sync_benchmarks.py`, which needs no database checkout and no build of the
site. With the GitHub CLI authenticated for the kernels' artifacts and PyYAML
installed, the same command runs locally:

```sh
python tools/sync_benchmarks.py
```

The importer accepts only what a full reference run produced. It reads completed
runs of the kernels' benchmark workflow on `main` that a push, the schedule, or
a request started, and from each run only the artifacts
`measure-results-linux-x86_64-<shard>`. Their website reports must come from the
run's commit with 12 timed blocks of at least 10 ms and 512 stability samples,
so that a short check of a pull request never enters. The reference conditions
are AVX2, float64, the row layout, and a batch of 4096. Each job processes at
most 12 runs in order and keeps a cursor with the attempts of the last 32 run
numbers, so that a rerun attempt is read again. It commits the cursor together
with every changed record, so an interrupted job or a rejected push leaves the
previous commit in place for the next attempt.

A new measurement challenges the two leaders of its map, and only a strict
improvement replaces one, so ties keep the leader. A changed score for a current
leader triggers one repair of that map's leaders. A report measured under other
conditions than the map's profile is staged under
`content/measurements/pending/` until every implementation of the map has
arrived under the new conditions, and then the whole cohort replaces the live
measurements at once, since a partial set measured differently cannot be
compared with the rest. After a withdrawal or an expired artifact, reimport the
complete map by hand.

### Submitting a measurement by hand

A manual submission uses a timing report and a stability report from the same
clean checkout of the kernels, made as their
[BUILDING.md](https://github.com/opentanuki/kernels/blob/main/BUILDING.md#measuring-speed-and-error)
describes. For each new implementation, with `SLUG` set to its directory name,
`REV` to the full commit of the kernels, and `TIMING` and `STABILITY` to the two
reports of its map, this command runs from the website checkout:

```sh
python tools/measurements.py ../kernels "$REV" "$TIMING" "$STABILITY" --candidate "$SLUG"
```

The command infers the slug when the timing report holds a single
implementation, which also keeps the parsing of the reports small. It reads the
map's profile and at most two leader records, writes the new record, and
replaces a leader only on a strict improvement, holding a lock on the map so
that two local submissions cannot race. Commit the files under
`content/measurements/<map>/` together, and with concurrent publishing jobs,
submit against the latest branch head and rerun the command after a conflicting
push.

### Replacing a whole map

The first import of a map, a change of benchmark protocol, the removal of a
leader, or a correction of earlier measurements needs a complete run instead.
With the native benchmark driver built and the extension installed, as the
kernels' BUILDING.md describes, these commands measure one map, named by its
directory in `MAP`, from the kernels checkout:

```sh
python benchmarks/run.py --exe build/ot_bench --map "$MAP" \
  --batch 1 17 4096 --blocks 12 --ms 10 --json timings.json --markdown timings.md
python -m stability --map "$MAP" --output accuracy.json --samples 512
```

From the website checkout, these commands then replace that map's measurements
and rebuild the site:

```sh
python tools/measurements.py ../kernels "$(git -C ../kernels rev-parse HEAD)" \
  ../kernels/timings.json ../kernels/accuracy.json --replace-map
python tools/build.py --database ../database
```

The import uses AVX2, float64, the row layout, and the largest complete batch
unless `--backend`, `--dtype`, `--layout`, or `--batch` says otherwise, and
`--direct` names the baseline when its implementation is not called `direct`. A
bulk import breaks exact ties by identifier and rejects reports measured under
incompatible profiles. A speedup needs a direct baseline at the same dimensions
and batch, and a card without measurements shows its operation counts or its
method.
