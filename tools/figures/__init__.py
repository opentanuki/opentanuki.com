"""Static SVG figures for the catalogue pages, drawn at build time in the site's colors.

The registry module lists every figure with its caption and chooses the figure of each page; the other modules
draw the figures: draw holds the shared primitives, operations the figures of the standard operations,
hypercomplex those of the Cayley-Dickson algebras and their relatives, families those of the families and
catalogue categories, and icons the small icons of the category cards.
"""

from .registry import FIGURES, Figure, category_for, category_icon, figure, for_category, for_family, for_map, for_object
