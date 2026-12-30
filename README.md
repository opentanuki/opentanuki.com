# Open TANUKI Website

This repository holds the source of [opentanuki.com](https://opentanuki.com/),
the website of Open TANUKI, an open database for algebraic complexity theory and
arithmetic algorithms. The site is a set of static pages built from the [Open
TANUKI database](https://github.com/opentanuki/database): every fact on a page
comes from a field of a record, and this repository supplies the prose, the
design, and the build.

For the full picture of Open TANUKI, see the [main
repository](https://github.com/opentanuki/opentanuki), the
[database](https://github.com/opentanuki/database), and the
[API](https://github.com/opentanuki/api).

## Overview

The build reads checkouts of the database, the [proof
graphs](https://github.com/opentanuki/proof-graphs), and the [circuit graph
tool](https://github.com/opentanuki/circuit-graph) beside this repository and
writes the site to `public/`. By default it builds the public site, which shows
only results with Lean proofs, and `--preview` adds the preview catalogue. With
Python, Node, and the packages in `package.json` installed by `npm install`,
these commands build the site and run the tests:

```sh
python tools/build.py --database ../database
python -m unittest discover -s tests
```

[BUILDING.md](BUILDING.md) explains how the build orders and dates pages, how
the results and the algorithm directory are generated, and how kernel
measurements are imported from the kernels repository.

## Repository layout

- `content/` holds the prose of the object, map, and family pages, the periodic
  table of the finite simple groups, and the imported kernel measurements in
  `content/measurements/`.
- `tools/` holds the build and its modules.
- `assets/` holds the stylesheet, the scripts, the fonts, and the images.
- `preview/` holds the data of the preview catalogue.
- `site.yml` holds the presentation settings, such as the categories of the
  catalogue page and the origins of results.
- `manifesto.md` holds the Open TANUKI manifesto.
- `tests/` holds the test suite.

## Licensing

Open TANUKI uses two licenses.

- **[Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE-CONTENT)** covers original prose, artwork, and mathematical content, including articles, illustrations, diagrams, proofs, tables, and curated mathematical records, to the extent protected by copyright or database rights.
- **[MIT](LICENSE)** covers the technical implementation, including source code, code examples, scripts, stylesheets, schemas, templates, build tools, and configuration.

In files that combine both, the prose, artwork, and mathematical content remain under CC BY 4.0 and the code remains under MIT. For example, a chart's artwork and explanatory text use CC BY 4.0, while the code that renders it uses MIT.

When reusing CC BY 4.0 material, credit Open TANUKI and the identified creators, retain supplied notices, link to the [source](https://opentanuki.com/) and [license](https://creativecommons.org/licenses/by/4.0/), and indicate any changes. Third-party materials retain their own licenses and attribution requirements.
