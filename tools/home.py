"""Render the landing pages with only the standard library and the shared layout."""

import os
from pathlib import Path
import shutil
import sys

from layout import ROOT, SLOGAN, page
import project_icons


OCTONION_GRAPH = "graphs/split-octonion-rank-char2/"


def proof_diagram():
    """A subgraph of the rank-19 proof, with arrows from prerequisites to their users."""
    graph = OCTONION_GRAPH
    arrow = ('<svg viewBox="0 0 16 30" width="16" height="30" aria-hidden="true">'
             '<path d="M8 30V2 M3 8L8 2L13 8"/></svg>')
    return f"""<figure class="home-proof">
<figcaption><a href="catalogue/maps/octonion-multiplication-characteristic-2/">Split octonion multiplication</a></figcaption>
<div class="proof-tree">
<a class="proof-result" href="{graph}#node-rank-19">Tensor rank 19 in characteristic 2</a>
<svg class="proof-fork" viewBox="0 0 240 38" preserveAspectRatio="none" aria-hidden="true">
<path d="M1 38V27Q1 19 9 19H231Q239 19 239 27V38 M120 19V2 M115 8L120 2L125 8"/>
</svg>
<div class="proof-bounds">
<a href="{graph}#node-no-eighteen">No 18-term decomposition over algebraically closed fields</a>
<a href="{graph}#node-algebraic-closure-reduction">Reduction to the algebraic closure of 𝔽₂</a>
{arrow}{arrow}
<a href="{graph}#node-six-wise-independent">Six-wise independence</a>
<a href="{graph}#node-rank-le-19">19 terms suffice</a>
</div>
</div>
</figure>"""


def product_diagram():
    """Four views of the direct Hamilton product, selected with native radio buttons."""
    sub = "₀₁₂₃"
    # The four leaves are x_p y_(p xor q) for output q. Pair them left to
    # right, then combine the two pairs. The second pair can be subtracted.
    gates = ("−+−", "+−+", "−++", "+−−")

    def view(q, ops):
        inputs, wires, nodes, terms = [], [], [], []
        for p, center in enumerate((63, 181, 299, 417)):
            left, right = f"x{sub[p]}", f"y{sub[p ^ q]}"
            sign = ("", ops[0], ops[2], "+" if ops[1] == ops[2] else "−")[p]
            terms.append(f"{sign} {left}{right}".strip())
            for offset, variable in ((-25, left), (25, right)):
                x = center + offset
                inputs.append(f'<text x="{x}" y="20">{variable}</text>')
                wires.append(f'M{x} 34 V39 Q{x} 44 {center} 63')
            nodes.append((center, 65, "×", "multiply"))
        for x, op in zip((122, 358), ops[:2]):
            for offset in (-59, 59):
                wires.append(f'M{x+offset} 65 V88 Q{x+offset} 98 {x+offset/2} 103 L{x} 115')
            nodes.append((x, 115, op, "combine"))
        for x in (122, 358):
            wires.append(f'M{x} 115 V139 Q{x} 150 {(x+240)/2} 155 L240 165')
        nodes.append((240, 165, ops[2], "combine"))
        symbols = "".join(
            f'<g class="{kind}"><circle cx="{x}" cy="{y}" r="16"/><text x="{x}" y="{y}">{op}</text></g>'
            for x, y, op, kind in nodes)
        return f"""
<input class="sr-only" type="radio" name="coordinate" id="coordinate-{q}"{" checked" if q == 0 else ""}>
<label for="coordinate-{q}">z{sub[q]}</label>
<div class="coordinate-view">
<svg viewBox="0 0 480 192" aria-hidden="true" focusable="false">
<path d="{' '.join(wires)}"/>{''.join(inputs)}{symbols}
</svg>
<div class="coordinate-formula">z{sub[q]} = {' '.join(terms)}</div>
</div>"""

    return f"""<fieldset class="home-circuit">
<legend class="sr-only">Select an output coefficient of the quaternion product</legend>
<span class="coordinate-title">Output coefficient</span>
{''.join(view(q, ops) for q, ops in enumerate(gates))}
</fieldset>"""


def result_buttons():
    projects = (
        ("periodic-table", "Classification of finite simple groups", project_icons.GROUPS),
        ("tensor-nonadditivity", "Tensor nonadditivity frontier", project_icons.TENSORS),
        ("matrix-multiplication-3x3-tensor-rank", "Tensor rank of 3×3 matrix multiplication", project_icons.MATRICES),
        ("cayley-dickson-multiplication", "Cayley–Dickson multiplication", project_icons.CAYLEY_DICKSON),
    )
    return "\n".join(
        f'<a class="project-card" href="results/{slug}/" aria-label="{label}" title="{label}">{icon}</a>'
        for slug, label, icon in projects
    )


def home_page():
    """The landing page, independent of database and benchmark inputs."""
    body = f"""<div class="landing">
<section class="home-intro" aria-labelledby="home-title">
<div class="intro-copy">
<h1 id="home-title">Open TANUKI</h1>
<p class="home-slogan">An open database for algebraic complexity theory and arithmetic algorithms.</p>
<p>Explore results verified in Lean, trace arithmetic circuits, and run optimized kernels directly from Python.</p>
<div class="home-actions">
<a class="home-primary" href="catalogue/">Explore Catalogue <span aria-hidden="true">→</span></a>
<a class="home-secondary" href="algorithms/">View Algorithms</a>
<a class="home-more" href="about/">Learn more</a>
</div>
</div>
<div class="home-portrait">
<img src="assets/home/tanuki-chan.webp" width="1199" height="1312" fetchpriority="high"
     alt="Tanuki-chan examining a glowing vial marked ℍ, the symbol for quaternions.">
</div>
</section>

<section class="home-example" aria-labelledby="explore-title">
<div class="example-copy">
<h2 id="explore-title">Follow the proofs</h2>
<p>Browse an ever-growing database of over 10,000 results on 400+ objects and nearly 1,500 maps, each with a verified and human-readable Lean proof.</p>
<p>Select a statement in the graph to see which results it uses and follow the links to its Lean source.</p>
<a class="home-link" href="catalogue/">Explore the database <span aria-hidden="true">→</span></a>
</div>
{proof_diagram()}
</section>

<section class="home-example home-results" aria-labelledby="results-title">
<div class="example-copy">
<h2 id="results-title">Explore new results</h2>
<ul>
<li>Split octonion multiplication has tensor rank 19 in characteristic 2.</li>
<li>There are explicit integer tensors, each with rank less than 2100, for which tensor rank is not additive under the direct product.</li>
<li>For Cayley–Dickson multiplication over ℚ, tensor rank and arithmetic complexity both grow nearly linearly with dimension.</li>
<li>The tensor rank of 3 × 3 matrix multiplication over ℂ is either 22 or 23.</li>
</ul>
<a class="home-link" href="results/">Browse all results <span aria-hidden="true">→</span></a>
</div>
<nav class="result-icons" aria-label="Research projects">
{result_buttons()}
</nav>
</section>

<section class="home-example home-trace" aria-labelledby="trace-title">
<div class="example-copy">
<h2 id="trace-title">Trace the circuits</h2>
<p>Follow an algorithm from its inputs to its outputs, one arithmetic operation at a time.</p>
<p>Choose a coefficient of <var>z</var> = <var>x</var><var>y</var> to trace the four products that give it.
The direct formula for <a href="catalogue/maps/quaternion-multiplication/">quaternion multiplication</a>
uses 16 products. The <a href="catalogue/circuits/quaternion-multiplication-8-products/">eight-product circuit</a>
shares work across all four coefficients.</p>
<a class="home-link" href="algorithms/">Examine the circuits <span aria-hidden="true">→</span></a>
</div>
{product_diagram()}
</section>

<section class="home-lab" aria-labelledby="python-title">
<div class="lab-copy">
<h2 id="python-title">Put it to work</h2>
<p>Run algorithms directly from Python. Open TANUKI selects a kernel for your CPU, verifies the download, and runs it locally.</p>
<div class="home-code">
<div class="code-heading">Python <button type="button" hidden>Copy code</button><span class="sr-only" role="status"></span></div>
<pre tabindex="0" aria-label="Python example"><code><span>import</span> numpy <span>as</span> np
<span>import</span> opentanuki <span>as</span> ot

multiply = ot.algorithm.get(
    map=<b>"quaternion-multiplication"</b>
)
one, i, j, k = np.eye(4)
print(multiply(i, j))  <i># [0. 0. 0. 1.]</i></code></pre>
</div>
<a class="home-link" href="https://github.com/opentanuki/opentanuki#installation">Get started with Python <span aria-hidden="true">→</span></a>
</div>
<img src="assets/home/laboratory.webp" alt="Tanuki-chan and Algy working together in their mathematics lab."
     width="1672" height="941" loading="lazy">
</section>

<hr class="home-divider">

<section class="home-contribute" aria-labelledby="contribute-title">
<div class="contribute-copy">
<h2 id="contribute-title">Contribute your result</h2>
<p>Have a sharper bound, a new algorithm, or a faster implementation? Find the map in the
<a href="catalogue/">catalogue</a> and submit your work through a pull request on GitHub.</p>
<p>Include a Lean proof with a new bound so others can check it and build on it.</p>
<a class="home-link" href="https://github.com/opentanuki/database/blob/main/docs/catalogue.md">Read the contribution guide <span aria-hidden="true">→</span></a>
</div>
<img src="assets/home/flower.webp" alt="Flower the unicorn smiling slightly as she types code at her computer."
     width="1672" height="941" loading="lazy">
</section>

<section class="home-example home-open" aria-labelledby="open-title">
<div class="example-copy">
<h2 id="open-title">Open is our first name</h2>
<p>Science should be free for everyone. Open TANUKI releases its code under the
<a href="https://github.com/opentanuki/opentanuki.com/blob/main/LICENSE">MIT License</a>
and its original data, proofs, writing, and artwork under
<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.</p>
<p>Backups and mirrors of the entire database and codebase are encouraged.</p>
<a class="home-link" href="https://github.com/orgs/opentanuki/repositories">Browse the repositories <span aria-hidden="true">→</span></a>
</div>
<img src="assets/opentanuki.png" width="192" height="192" loading="lazy" alt="Tanuki-chan looking smug.">
</section>

<p class="home-contact">If you want to learn more about Open TANUKI and its mission, read the
<a href="manifesto/">manifesto</a>. For questions or to discuss the project, contact its creator and maintainer,
<a href="https://algebraity.moe/contact">Algebraity</a>.</p>
</div>"""
    description = f"{SLOGAN}. Explore Lean proofs, arithmetic circuits, and native kernels for Python."
    head = f"""<meta name="description" content="{description}">
<link rel="stylesheet" href="assets/home/home.css">
<script defer src="assets/home/copy.js"></script>
"""
    return page("Home", body, None, False, head=head)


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
