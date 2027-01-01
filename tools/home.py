"""Render the landing page with only the standard library and the shared layout."""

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


def update(out, assets=ROOT / "assets"):
    """Overlay the homepage and source assets, leaving generated indexes and viewers alone."""
    if not (out / "catalogue/index.html").is_file():
        raise SystemExit("A previously built catalogue is required")
    for directory in ("home", "fonts"):
        dest = out / "assets" / directory
        if dest.is_dir():
            shutil.rmtree(dest)
    shutil.copytree(assets, out / "assets", dirs_exist_ok=True)
    (out / "index.html").write_text(home_page(), encoding="utf-8")


if __name__ == "__main__":
    update(Path(sys.argv[1]))
