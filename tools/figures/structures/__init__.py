"""Figures of the structures with one operation, the rings, and the fields, one module per share so that their
authors never edit the same file: simple groups (simple_groups), loops, quasigroups, magmas, semigroups, and
quandles (loops), other groups (groups), Lie groups and infinite groups (lie_groups), rings and fields (rings), and the
representation maps (representations). Each module defines FIGURES,
a list of Figure records, and may define OBJECTS, a map from object slugs to figure keys, and FAMILIES, a map from
family slugs to figure keys."""

from importlib import import_module

PARTS = ("simple_groups", "loops", "groups", "lie_groups", "rings", "representations")


def collect():
    """The figures and the object and family choices of every part."""
    figures, objects, families = [], {}, {}
    for name in PARTS:
        module = import_module(f".{name}", __name__)
        figures += getattr(module, "FIGURES", [])
        objects.update(getattr(module, "OBJECTS", {}))
        families.update(getattr(module, "FAMILIES", {}))
    return figures, objects, families
