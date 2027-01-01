"""Render the landing pages with only the standard library and the shared layout."""

import os
from pathlib import Path
import shutil
import sys

from layout import ROOT, SLOGAN, page


def home_page():
    """The landing page, independent of database and benchmark inputs."""
    sections = [("catalogue/", "Catalogue", "Algebras, the maps they define, and the bounds on their complexity."),
                ("results/", "Results", "Every result by date, with its proof."),
                ("graphs/", "Proof graphs", "The statements of the Lean proofs and how they depend on each other."),
                ("algorithms/", "Algorithms", "Search algorithms and circuits by map, object, or operation count."),
                ("resources/", "Resources", ""), ("about/", "About", "")]
    items = "".join(f'<li><a href="{href}">{label}</a>{f"<p>{text}</p>" if text else ""}</li>' for href, label, text in sections)
    body = (f'<section class="hero"><h1>Open TANUKI</h1><p class="lede">{SLOGAN}</p></section><ul class="all-list">{items}</ul>')
    description = ("Browse algebraic complexity bounds, Lean proofs, arithmetic circuits, "
                   "and measured implementations in the Open TANUKI catalogue.")
    return page("Home", body, None, False, head=f'<meta name="description" content="{description}">\n')


def about_page():
    """Project introduction and short answers, independent of the catalogue build."""
    body = """<div class="about-page">
<section class="hero">
<h1>About</h1>
<p>Open TANUKI is a database dedicated to storing results in algebraic and arithmetic complexity theory,
making them verifiable and accessible to humans through Lean proofs and attractive, interactive graphs,
and making them immediately applicable through efficient low-level kernels for most of the maps included here.
The entire site, the database, and the tools used to create them are open source and available in the
<a href="https://github.com/orgs/opentanuki/repositories">GitHub repositories</a>,
where anyone can contribute new results or implementations to the database.</p>
<p>For answers to specific questions about Open TANUKI, check the Q&amp;A drop-down boxes below.
To better understand what Open TANUKI is, why you should use it and consider contributing to it,
and what broader change in mathematical infrastructure it represents, read
<a href="../manifesto/">the Open TANUKI manifesto</a>.</p>
<p>For direct inquiries, contact the project’s creator and maintainer,
<a href="https://algebraity.com">Algebraity (Harrison Lemley)</a>.</p>
</section>
<section class="questions" aria-labelledby="questions">
<h2 id="questions">Q&amp;A</h2>
<details><summary>What does Open TANUKI stand for?</summary>
<p>Open Theoretical and Algorithmic Nexus for Understanding, Knowledge, and Information.</p></details>
<details><summary>How can I find what is known about a specific object or map?</summary>
<p>Search the <a href="../catalogue/">Catalogue</a> for an object or map to view its definition and all the results
recorded about it. You can also search the <a href="../results/">Results</a> page for specific theorems and statements.</p></details>
<details><summary>How can I check a result?</summary>
<p>Open a result and follow its proof link. From there, you can use the interactive proof graph to trace the
Lean proof that establishes the result and see which statements and proofs it depends on. You can also view the
<a href="https://github.com/opentanuki/lean-proofs">Lean source files</a> on GitHub.</p></details>
<details><summary>What is the difference between a circuit and a kernel?</summary>
<p>A circuit lists the arithmetic steps used to compute a map. A kernel is an implementation that runs those steps
on a computer. The <a href="../algorithms/">Algorithms directory</a> lets you explore circuits and compare
measurements where available. The difference is important to understand because a circuit with fewer operations
can sometimes take longer to run on a CPU, so the database differentiates benchmarked code from theoretical circuits.</p></details>
<details><summary>How can I contribute a result or implementation?</summary>
<p>Start with the <a href="https://github.com/opentanuki/database/blob/main/docs/catalogue.md">contribution guide</a>.
Find the relevant map and use its identifier to connect your contribution to the existing records.
Submit a pull request with the result and its Lean proof, or with the implementation of a circuit.</p></details>
<details><summary>Can I reuse the data and code?</summary>
<p>Yes. Open TANUKI publishes its content under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>
and its code under the <a href="https://opensource.org/license/mit">MIT license</a>.
See <a href="../resources/">Resources</a> for licensing and attribution details.</p></details>
</section></div>"""
    return page("About", body, "about", False, root="../")


def not_found_page(root):
    """A missing URL can have any depth, so all links start at the deployment root."""
    body = f"""<section class="not-found">
<div class="error-number" aria-hidden="true">4<img src="{root}assets/opentanuki.png" alt="" width="128" height="128">4</div>
<h1><span class="sr-only">404 · </span>Page not found</h1>
<p>This address doesn’t point to a page in Open TANUKI.</p>
<form class="search" action="{root}catalogue/search/" method="get" role="search">
<label class="sr-only" for="q">Search the catalogue</label>
<input id="q" type="search" name="q" placeholder="Search the catalogue by name or ID">
<button type="submit">Search</button>
</form>
<p class="error-links"><a href="{root}">Home</a><a href="{root}catalogue/">Catalogue</a>
<a href="{root}algorithms/">Algorithms</a></p>
</section>"""
    return page("404 · Page not found", body, None, False, root=root, head='<meta name="robots" content="noindex">\n')


def landing_pages():
    # GitHub Pages serves 404.html at the requested URL. Local previews are served from /.
    base = "https://opentanuki.github.io/opentanuki.com/" if os.getenv("GITHUB_ACTIONS") else "/"
    return {"index.html": home_page(), "about/index.html": about_page(),
            "404.html": not_found_page(os.getenv("PAGES_BASE_URL", base).rstrip("/") + "/")}


def update(out, assets=ROOT / "assets"):
    """Overlay the landing pages and source assets, leaving generated indexes and viewers alone."""
    if not (out / "catalogue/index.html").is_file():
        raise SystemExit("A previously built catalogue is required")
    for directory in ("home", "fonts"):
        dest = out / "assets" / directory
        if dest.is_dir():
            shutil.rmtree(dest)
    shutil.copytree(assets, out / "assets", dirs_exist_ok=True)
    for path, html in landing_pages().items():
        (out / path).parent.mkdir(parents=True, exist_ok=True)
        (out / path).write_text(html, encoding="utf-8")


if __name__ == "__main__":
    update(Path(sys.argv[1]))
