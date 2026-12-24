"""Figures of the algebras added for applications, one module per area, so that their authors never edit the same
file: hypercomplex (a), matrices and Lie algebras (b), geometric algebra and physics (c), signal processing (d),
and cryptography and coding (e). Each module defines FIGURES, a list of Figure records, and may define OBJECTS, a
map from object slugs to figure keys."""

from importlib import import_module

PARTS = ("part_a", "part_b", "part_c", "part_d", "part_e", "part_f", "part_g")


def collect():
    """The figures and the object choices of every part."""
    figures, objects = [], {}
    for name in PARTS:
        module = import_module(f".{name}", __name__)
        figures += getattr(module, "FIGURES", [])
        objects.update(getattr(module, "OBJECTS", {}))
    return figures, objects
