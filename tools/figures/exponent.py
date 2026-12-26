"""The step plot of the best known upper bound on the exponent of matrix multiplication over time.

Unlike the registered figures, which are fixed drawings, this chart is drawn from the theorem records that the
results page passes in. It keeps the shared primitives and label sizes of draw, and takes its colors from the CSS
variables of the periodic table, so that it matches the frontier grid and the project cards.
"""

from html import escape
import math

from .draw import NOTE, THIN, GUIDE, circle, line, note, path, svg

# colors of the periodic table, resolved by the page's style sheet
GOLD, ORANGE, GRID, AXIS, MUTED, PANEL = ("var(--heading)", "var(--orange)", "var(--line)", "var(--line-strong)",
                                          "var(--muted)", "var(--panel)")
WIDTH, HEIGHT = 720, 300
LEFT, RIGHT, TOP, BOTTOM = 48, 16, 14, 34


def _ticks(low, high, step):
    first = math.ceil(low / step - 1e-9)
    return [k * step for k in range(first, math.floor(high / step + 1e-9) + 1)]


def bound_steps(steps, start, end, low, high, title):
    """The step plot of an upper bound that only decreases, from the year start to the year end.

    steps lists dicts in time order with the position x as a fractional year, the bound y, a hover title, and
    preprint set when only an unrefereed preprint supports the step; low and high are the range of the vertical
    axis. A step from a preprint is drawn dashed in orange with an open marker, and every other step solid in gold
    with a filled marker."""
    plot_w, plot_h = WIDTH - LEFT - RIGHT, HEIGHT - TOP - BOTTOM

    def px(year):
        return LEFT + (year - start) / (end - start) * plot_w

    def py(value):
        return TOP + (high - value) / (high - low) * plot_h

    parts = []
    # the frame: horizontal grid lines with their values, and decade marks along the time axis
    for value in _ticks(low, high, 0.2):
        parts.append(line(LEFT, py(value), WIDTH - RIGHT, py(value), GRID, GUIDE))
        parts.append(note(LEFT - 8, py(value), f"{value:.1f}", NOTE, MUTED, anchor="end"))
    for year in _ticks(start, end, 10):
        parts.append(line(px(year), TOP + plot_h, px(year), TOP + plot_h + 5, AXIS, THIN))
        parts.append(note(px(year), TOP + plot_h + 18, str(int(year)), NOTE, MUTED))
    parts.append(line(LEFT, TOP + plot_h, WIDTH - RIGHT, TOP + plot_h, AXIS, THIN))
    parts.append(line(LEFT, TOP, LEFT, TOP + plot_h, AXIS, THIN))

    # each step holds its bound until the next one, and the last until the end of the axis
    markers = []
    for i, step in enumerate(steps):
        x0, y0 = px(step["x"]), py(step["y"])
        x1 = px(steps[i + 1]["x"]) if i + 1 < len(steps) else px(end)
        color, dash = (ORANGE, "5 4") if step["preprint"] else (GOLD, None)
        if i:
            # the drop from the previous bound takes the style of the theorem that causes it
            parts.append(line(x0, py(steps[i - 1]["y"]), x0, y0, color, 1.6, dash=dash))
        parts.append(path(f"M{x0:.1f},{y0:.1f} H{x1:.1f}", color, 1.6, dash=dash))
        fill = PANEL if step["preprint"] else GOLD
        markers.append(f'<g>{circle(x0, y0, 3.6, fill=fill, stroke=color, width=1.4)}'
                       f'<title>{escape(step["title"])}</title></g>')
    return svg("bound-steps", HEIGHT, parts + markers, title, width=WIDTH, css="figure-svg chart")
