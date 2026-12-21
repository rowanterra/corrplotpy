"""A thin R base-graphics layer on top of matplotlib.

corrplot is written for R's base graphics: ``symbols()``, ``segments()``,
``rect()``, ``polygon()``, ``text()`` and ``strwidth()``, all in user
coordinates with ``asp = 1``. Porting the drawing code becomes mechanical once
those calls exist in Python, so this module provides them with R's semantics:

* sizes are given in user (data) units, not points, matching
  ``symbols(..., inches = FALSE)``;
* ``cex`` multiplies a device point size, as in R;
* ``lwd`` is in R units of 1/96 inch, converted to typographic points;
* ``pch`` accepts R's integer symbol codes;
* ``font`` accepts R's 1 to 4 (plain, bold, italic, bold italic);
* ``strwidth`` measures a string in user units, so the label margin
  calculation can iterate exactly as R's does;
* text is set in a Helvetica-metric face by default, because that is what R's
  device measures with, and margins computed from string widths only match if
  the widths do.

Nothing here is corrplot-specific.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

import matplotlib.colors as mcolors
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle, Polygon, Rectangle

from .plotmath import is_plotmath, plotmath_to_mathtext
from .rcolors import R_COLORS

__all__ = ["RCanvas", "PCH_MARKERS", "PCH_SIZE_PER_CEX",
           "R_LWD_TO_POINTS", "HELVETICA_METRIC_STACK", "FONT_ALIASES",
           "resolve_font", "installed_families", "r_label", "root_figure",
           "contrast_color"]

# R's lwd unit is 1/96 inch; a typographic point is 1/72 inch.
R_LWD_TO_POINTS = 72.0 / 96.0

# Size of an R plotting symbol, in points, per unit of cex at a 12 point
# device. R's engine sets the symbol half-width to RADIUS times a character
# height, which works out to this factor; measured against R at cex 1, 2, 3
# and 4 and at device point sizes 12 and 24.
PCH_SIZE_PER_CEX = 0.48

# R draws the plus, diamond and star families a factor of sqrt(2) larger than
# the square, circle and cross families.
_PCH_LARGE = {3, 5, 8, 9, 11, 12, 13, 14, 23}

# R plotting symbols. Codes 21 to 25 take a separate fill in R; the fill is
# handled by the caller through the facecolor argument.
PCH_MARKERS: dict[int, str] = {
    0: "s", 1: "o", 2: "^", 3: "+", 4: "x", 5: "D", 6: "v",
    7: "x", 8: "*", 9: "d", 10: "o", 11: "*", 12: "P", 13: "o",
    14: "s", 15: "s", 16: "o", 17: "^", 18: "D", 19: "o", 20: "o",
    21: "o", 22: "s", 23: "D", 24: "^", 25: "v",
}

# R's default sans device font has Helvetica metrics (Nimbus Sans on most
# Linux installs, Helvetica on macOS, Arial on Windows). matplotlib's default
# is DejaVu Sans, which is about 11 percent wider for lowercase text, so label
# margins computed from measured string widths come out wider than R's. The
# stack below prefers metric-compatible faces and falls back to whatever is
# installed.
HELVETICA_METRIC_STACK = ["Nimbus Sans", "Nimbus Sans L", "Helvetica", "Arial",
                          "Liberation Sans", "FreeSans", "DejaVu Sans"]

# A font name that a user asks for is often absent, but a metric-compatible
# face is usually present. Each list starts with the name asked for and then
# gives faces with compatible metrics, which keeps the label space close to
# the original; the exact text extent still depends on the installed font.
FONT_ALIASES: dict[str, list[str]] = {
    "helvetica": HELVETICA_METRIC_STACK,
    "arial": ["Arial", "Liberation Sans", "Arimo", "Helvetica", "Nimbus Sans",
              "FreeSans", "DejaVu Sans"],
    "nimbus sans": HELVETICA_METRIC_STACK,
    "calibri": ["Calibri", "Carlito", "Liberation Sans", "DejaVu Sans"],
    "carlito": ["Carlito", "Calibri", "Liberation Sans", "DejaVu Sans"],
    "times new roman": ["Times New Roman", "Liberation Serif", "Tinos",
                        "Nimbus Roman", "Times", "FreeSerif", "DejaVu Serif"],
    "times": ["Times", "Times New Roman", "Liberation Serif", "Nimbus Roman",
              "FreeSerif", "DejaVu Serif"],
    "georgia": ["Georgia", "Gelasio", "Liberation Serif", "DejaVu Serif"],
    "courier new": ["Courier New", "Liberation Mono", "Cousine", "Nimbus Mono PS",
                    "FreeMono", "DejaVu Sans Mono"],
    "bierstadt": ["Bierstadt", "Liberation Sans", "Helvetica", "DejaVu Sans"],
}

# R font codes to matplotlib (weight, style).
_FONTS = {1: ("normal", "normal"), 2: ("bold", "normal"),
          3: ("normal", "italic"), 4: ("bold", "italic")}


def _as_color_list(x, n: int) -> list:
    """Recycle a color or sequence of colors to length ``n``, R style."""
    if x is None or isinstance(x, str) or isinstance(x, tuple):
        return [x] * n
    x = list(x)
    if len(x) == 0:
        return [None] * n
    return [x[i % len(x)] for i in range(n)]


class RCanvas:
    """R base-graphics primitives bound to one matplotlib Axes.

    Parameters
    ----------
    ax
        Target axes.
    pointsize
        Device point size that ``cex = 1`` refers to. R's default device
        point size is 12.
    font_family
        Font family or list of families, tried in order. Defaults to
        :data:`HELVETICA_METRIC_STACK`, which matches R's device metrics.

    Attributes
    ----------
    ax : matplotlib.axes.Axes
    pointsize : float
    font_family : list of str
    """

    def __init__(self, ax, pointsize: float = 12.0, font_family=None):
        self.ax = ax
        self.pointsize = float(pointsize)
        self.font_family = resolve_font(font_family)
        self._renderer = None
        # R's base graphics is a painter's model: later calls cover earlier
        # ones. matplotlib sorts by zorder first and insertion order second,
        # so each artist gets its own increasing zorder. The counter lives on
        # the axes, not the canvas, so a second corrplot drawn with add=True
        # keeps painting on top instead of restarting underneath.
        if not hasattr(ax, "_corrplotpy_zorder"):
            ax._corrplotpy_zorder = 1.0

    def _next_z(self) -> float:
        """Next zorder in the painter's sequence."""
        self.ax._corrplotpy_zorder += 1.0
        return self.ax._corrplotpy_zorder

    # ------------------------------------------------------------------
    # measurement
    # ------------------------------------------------------------------
    @property
    def renderer(self):
        """A renderer usable for text measurement."""
        if self._renderer is None:
            self._renderer = _text_renderer(root_figure(self.ax.figure))
        return self._renderer

    def invalidate(self) -> None:
        """Drop the cached renderer after the axes limits change."""
        self._renderer = None

    def _data_per_pixel(self, axis: str = "x") -> float:
        """Size of one display pixel in data units along ``axis``."""
        bbox = self.ax.get_window_extent(self.renderer)
        if axis == "y":
            lo, hi = self.ax.get_ylim()
            extent = bbox.height
        else:
            lo, hi = self.ax.get_xlim()
            extent = bbox.width
        if extent <= 0:
            return 0.0
        return (hi - lo) / extent

    def strwidth(self, s, cex: float = 1.0) -> Any:
        """R's ``strwidth()``: width of a string in user units.

        Parameters
        ----------
        s
            A string, or an iterable of strings (the maximum is not taken;
            an array of widths is returned).
        cex
            Character expansion.

        Returns
        -------
        float or numpy.ndarray
        """
        single = isinstance(s, str)
        items = [s] if single else list(s)
        scale = self._data_per_pixel()
        widths = []
        for item in items:
            # The text has to be visible while it is measured: matplotlib
            # returns a unit box for an invisible artist.
            t = self.ax.text(0, 0, _mathtext(item), fontsize=self.pointsize * cex,
                             family=self.font_family)
            bb = t.get_window_extent(renderer=self.renderer)
            t.remove()
            widths.append(bb.width * scale)
        if single:
            return float(widths[0])
        return np.array(widths)

    def strheight(self, s: str, cex: float = 1.0) -> float:
        """R's ``strheight()``: height of a string in user units."""
        scale = self._data_per_pixel("y")
        t = self.ax.text(0, 0, _mathtext(s), fontsize=self.pointsize * cex,
                         family=self.font_family)
        bb = t.get_window_extent(renderer=self.renderer)
        t.remove()
        return bb.height * scale

    # ------------------------------------------------------------------
    # drawing
    # ------------------------------------------------------------------
    def symbols_circles(self, pos, radii, fg, bg) -> None:
        """R's ``symbols(circles =, inches = FALSE)``.

        Parameters
        ----------
        pos
            ``(n, 2)`` array of centers in user units.
        radii
            Radii in x user units.
        fg
            Border colors, scalar or per symbol. ``None`` or ``'NA'`` omits.
        bg
            Fill colors, scalar or per symbol.
        """
        pos = np.atleast_2d(np.asarray(pos, dtype=float))
        radii = np.atleast_1d(np.asarray(radii, dtype=float))
        fgs, bgs = _as_color_list(fg, len(pos)), _as_color_list(bg, len(pos))
        for (x, y), r, f, b in zip(pos, radii, fgs, bgs):
            self.ax.add_patch(Circle((x, y), r,
                                     facecolor=_col(b), edgecolor=_col(f),
                                     linewidth=R_LWD_TO_POINTS,
                                     zorder=self._next_z()))

    def symbols_squares(self, pos, sides, fg, bg) -> None:
        """R's ``symbols(squares =, inches = FALSE)``."""
        pos = np.atleast_2d(np.asarray(pos, dtype=float))
        sides = np.atleast_1d(np.asarray(sides, dtype=float))
        self._rect_collection(pos, sides, sides, fg, bg)

    def symbols_rectangles(self, pos, widths, heights, fg, bg) -> None:
        """R's ``symbols(rectangles =, inches = FALSE)``."""
        pos = np.atleast_2d(np.asarray(pos, dtype=float))
        widths = np.atleast_1d(np.asarray(widths, dtype=float))
        heights = np.atleast_1d(np.asarray(heights, dtype=float))
        self._rect_collection(pos, widths, heights, fg, bg)

    def _rect_collection(self, pos, widths, heights, fg, bg) -> None:
        fgs, bgs = _as_color_list(fg, len(pos)), _as_color_list(bg, len(pos))
        for (x, y), w, h, f, b in zip(pos, widths, heights, fgs, bgs):
            self.ax.add_patch(Rectangle((x - w / 2.0, y - h / 2.0), w, h,
                                        facecolor=_col(b), edgecolor=_col(f),
                                        linewidth=R_LWD_TO_POINTS,
                                        zorder=self._next_z()))

    def polygon(self, xy, border, col, lwd: float = 1.0) -> None:
        """R's ``polygon()``, with ``NA`` rows separating sub-polygons.

        Parameters
        ----------
        xy
            ``(n, 2)`` array; rows of NaN start a new polygon, as R's NA rows do.
        border
            Border color, or None for no border.
        col
            Fill color, scalar or one per sub-polygon.
        lwd
            Line width in R units.
        """
        xy = np.asarray(xy, dtype=float)
        breaks = np.where(np.isnan(xy[:, 0]))[0]
        pieces, start = [], 0
        for b in breaks:
            if b > start:
                pieces.append(xy[start:b])
            start = b + 1
        if start < len(xy):
            pieces.append(xy[start:])
        cols = _as_color_list(col, len(pieces))
        borders = _as_color_list(border, len(pieces))
        for piece, c, bd in zip(pieces, cols, borders):
            if len(piece) < 3:
                continue
            self.ax.add_patch(Polygon(piece, closed=True, facecolor=_col(c),
                                      edgecolor=_col(bd),
                                      linewidth=lwd * R_LWD_TO_POINTS,
                                      zorder=self._next_z()))

    def segments(self, x0, y0, x1, y1, col="black", lwd: float = 1.0,
                 linestyle="-", zorder=None) -> None:
        """R's ``segments()``."""
        x0, y0, x1, y1 = (np.atleast_1d(np.asarray(v, dtype=float))
                          for v in (x0, y0, x1, y1))
        if min(len(x0), len(y0), len(x1), len(y1)) == 0:
            return
        n = max(len(x0), len(y0), len(x1), len(y1))
        segs = [[(x0[i % len(x0)], y0[i % len(y0)]),
                 (x1[i % len(x1)], y1[i % len(y1)])] for i in range(n)]
        cols = [_col(c) for c in _as_color_list(col, n)]
        self.ax.add_collection(LineCollection(
            segs, colors=cols, linewidths=lwd * R_LWD_TO_POINTS,
            linestyles=linestyle,
            zorder=self._next_z() if zorder is None else zorder))

    def rect(self, x1, y1, x2, y2, border="black", col=None,
             lwd: float = 1.0) -> None:
        """R's ``rect()``."""
        x1, y1, x2, y2 = (np.atleast_1d(np.asarray(v, dtype=float))
                          for v in (x1, y1, x2, y2))
        if min(len(x1), len(y1), len(x2), len(y2)) == 0:
            return
        n = max(len(x1), len(y1), len(x2), len(y2))
        borders = _as_color_list(border, n)
        cols = _as_color_list(col, n)
        for i in range(n):
            xa, ya = x1[i % len(x1)], y1[i % len(y1)]
            xb, yb = x2[i % len(x2)], y2[i % len(y2)]
            self.ax.add_patch(Rectangle((min(xa, xb), min(ya, yb)),
                                        abs(xb - xa), abs(yb - ya),
                                        facecolor=_col(cols[i]),
                                        edgecolor=_col(borders[i]),
                                        linewidth=lwd * R_LWD_TO_POINTS,
                                        zorder=self._next_z()))

    def text(self, x, y, labels, col="black", cex: float = 1.0,
             font: int = 1, srt: float = 0.0, adj=(0.5, 0.5), pos=None,
             offset: float = 0.5, zorder=None) -> None:
        """R's ``text()``.

        Parameters
        ----------
        x, y
            Anchor coordinates.
        labels
            String or sequence of strings. A leading ``:``, ``=`` or ``$``
            marks a plotmath expression, rendered here as matplotlib mathtext.
        col, cex, font
            Color, character expansion, and R font code 1 to 4.
        srt
            Rotation in degrees.
        adj
            R's ``adj``: 0 left/bottom, 0.5 centered, 1 right/top.
        pos
            R's ``pos``: 1 below, 2 left, 3 above, 4 right, offset by
            ``offset`` character widths. Overrides ``adj`` when given.
        offset
            Offset in character widths, used with ``pos``.
        """
        x = np.atleast_1d(np.asarray(x, dtype=float))
        y = np.atleast_1d(np.asarray(y, dtype=float))
        if isinstance(labels, str):
            labels = [labels] * max(len(x), len(y))
        labels = [r_label(v) for v in labels]
        if min(len(x), len(y), len(labels)) == 0:
            return
        n = max(len(x), len(y), len(labels))
        cols = _as_color_list(col, n)
        weight, style = _FONTS.get(int(font), _FONTS[1])
        size = self.pointsize * cex
        char = self.strwidth("m", cex) * offset if pos is not None else 0.0

        for i in range(n):
            xi, yi = x[i % len(x)], y[i % len(y)]
            label = labels[i % len(labels)]
            ha, va, rotation_mode = _adj_to_align(adj, srt)
            if pos == 1:
                xi, yi, ha, va = xi, yi - char, "center", "top"
            elif pos == 2:
                xi, yi, ha, va = xi - char, yi, "right", "center_baseline"
            elif pos == 3:
                xi, yi, ha, va = xi, yi + char, "center", "bottom"
            elif pos == 4:
                xi, yi, ha, va = xi + char, yi, "left", "center_baseline"
            self.ax.text(xi, yi, _mathtext(label), color=_col(cols[i]),
                         fontsize=size, fontweight=weight, fontstyle=style,
                         family=self.font_family,
                         rotation=srt, rotation_mode=rotation_mode,
                         ha=ha, va=va,
                         zorder=self._next_z() if zorder is None else zorder)

    def points(self, x, y, pch=4, col="black", cex: float = 1.0,
               lwd: float = 1.0, zorder=None) -> None:
        """R's ``points()`` with integer or character ``pch``.

        A character ``pch`` is drawn as text, as R does.
        """
        x = np.atleast_1d(np.asarray(x, dtype=float))
        y = np.atleast_1d(np.asarray(y, dtype=float))
        if isinstance(pch, str) and len(pch) > 0 and not pch.isdigit():
            self.text(x, y, pch, col=col, cex=cex, zorder=zorder)
            return
        code = int(pch)
        marker = PCH_MARKERS.get(code, "x")
        filled = code in (15, 16, 17, 18, 19, 20)
        size = PCH_SIZE_PER_CEX * self.pointsize * cex
        if code in _PCH_LARGE:
            size *= math.sqrt(2)
        self.ax.plot(x, y, linestyle="none", marker=marker,
                     markersize=size,
                     markeredgecolor=_col(col),
                     markerfacecolor=_col(col) if filled else "none",
                     markeredgewidth=lwd * R_LWD_TO_POINTS,
                     zorder=self._next_z() if zorder is None else zorder)


def root_figure(fig):
    """The figure that owns ``fig``, which is ``fig`` itself unless ``fig``
    is a matplotlib ``SubFigure``."""
    return getattr(fig, "figure", None) or fig


def _text_renderer(fig):
    """Draw ``fig`` once and return a renderer that measures its text.

    The Agg canvas and the window canvases derived from it have
    ``get_renderer()``. The canvases of the pdf, svg, ps, pgf, template, and
    cairo backends, and the canvas of a ``Figure`` made without pyplot, do
    not. The text is then measured on a temporary Agg canvas and the
    figure's own canvas is put back, so each backend has the layout that
    the Agg backend has.
    """
    canvas = fig.canvas
    if hasattr(canvas, "get_renderer"):
        canvas.draw()
        return canvas.get_renderer()
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    try:
        agg = FigureCanvasAgg(fig)
        agg.draw()
        return agg.get_renderer()
    finally:
        fig.set_canvas(canvas)


def installed_families() -> set:
    """Names of the font families that matplotlib can use on this computer."""
    import matplotlib.font_manager as fm

    return {f.name for f in fm.fontManager.ttflist}


@lru_cache(maxsize=None)
def _draws_small_text(family: str, hinting: str) -> bool:
    """Whether matplotlib can draw ``family`` at small sizes.

    matplotlib 3.11 stops with "failed to load glyph" for small text in the
    Helvetica of macOS (https://github.com/matplotlib/matplotlib/issues/32650).
    The test loads the letters and digits at 4 to 24 pixels, so a matplotlib
    release without the error uses the font again. ``hinting`` is the value
    of ``rcParams['text.hinting']`` and is part of the cache key, because the
    hinting mode decides how a glyph is loaded.
    """
    from matplotlib.backends.backend_agg import get_hinting_flag
    from matplotlib.font_manager import FontProperties, findfont, get_font

    text = "".join(chr(code) for code in range(33, 127))
    for weight, style in _FONTS.values():
        prop = FontProperties(family=[family], weight=weight)
        prop.set_style(style)  # type: ignore[arg-type]
        path = findfont(prop)
        font = get_font(path)
        for half_pixels in range(8, 49):
            font.clear()
            font.set_size(half_pixels / 2.0, 72)
            try:
                font.set_text(text, 0.0, flags=get_hinting_flag())
            except RuntimeError:
                return False
    return True


def resolve_font(font_family=None, warn: bool = True) -> list:
    """Turn a font request into a list of families that are installed.

    A name with a known metric-compatible substitute (Arial, Calibri, Times
    New Roman and others) expands to that substitute list first. Families that
    the computer does not have are then removed, because matplotlib logs a
    warning for each missing family once for each text object. Helvetica is
    also removed when matplotlib cannot draw it at small sizes, which happens
    on macOS, and Arial, which has the same metrics, takes its place.

    Parameters
    ----------
    font_family
        A family name, a list of names, or None for the default stack, which
        has the metrics of the font that the R device uses.
    warn
        Give a warning when the family asked for is absent and another face
        takes its place.

    Returns
    -------
    list of str

    Examples
    --------
    >>> from corrplotpy._rbase import resolve_font
    >>> isinstance(resolve_font('Times New Roman'), list)
    True
    """
    if font_family is None:
        stack = list(HELVETICA_METRIC_STACK)
        asked = None
    else:
        names = [font_family] if isinstance(font_family, str) else list(font_family)
        if not names or not all(isinstance(nm, str) and nm.strip() for nm in names):
            raise ValueError("font_family must be a family name or a "
                             "non-empty sequence of names; got %r"
                             % (font_family,))
        asked = names[0]
        stack = []
        for name in names:
            for candidate in FONT_ALIASES.get(str(name).lower(), [name]):
                if candidate not in stack:
                    stack.append(candidate)

    available = installed_families()
    if "Helvetica" in available and "Helvetica" in stack:
        from matplotlib import rcParams

        if not _draws_small_text("Helvetica", str(rcParams["text.hinting"])):
            available = available - {"Helvetica"}
    found = [name for name in stack if name in available]

    if not found:
        found = [name for name in HELVETICA_METRIC_STACK if name in available]
    if warn and asked is not None and asked not in available:
        import warnings

        warnings.warn("font family %r is not installed, or matplotlib cannot "
                      "draw it at small sizes; %r is used instead"
                      % (asked, found[0] if found else "the default"),
                      stacklevel=3)
    return found or list(stack)


def _col(c):
    """Translate an R color to something matplotlib accepts.

    Handles R's ``NA``, R's color names (which differ from matplotlib's:
    R's ``grey`` is #BEBEBE, matplotlib's is #808080), and passes hex
    strings and matplotlib names through untouched.
    """
    if c is None:
        return "none"
    if isinstance(c, float) and np.isnan(c):
        return "none"
    if isinstance(c, str):
        if c.upper() == "NA":
            return "none"
        if c.startswith("#"):
            return c
        hit = R_COLORS.get(c)
        if hit is not None:
            return hit
    return c


def _luminance(color) -> float:
    """Relative luminance of one color, as WCAG 2.1 defines it."""
    def linear(channel: float) -> float:
        if channel <= 0.04045:
            return channel / 12.92
        return ((channel + 0.055) / 1.055) ** 2.4

    r, g, b = mcolors.to_rgb(_col(color))
    return 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b)


def _contrast_ratio(one, other) -> float:
    """Contrast ratio of two colors, from 1 to 21."""
    a, b = _luminance(one), _luminance(other)
    high, low = max(a, b), min(a, b)
    return (high + 0.05) / (low + 0.05)


def contrast_color(background, dark: str = "black",
                   light: str = "white") -> str:
    """Give the more readable of two text colors on one background.

    The method is WCAG 2.1: each channel goes from sRGB to linear light,
    the three parts take the weights 0.2126, 0.7152 and 0.0722, and the
    contrast ratio of two colors is (L1 + 0.05) / (L2 + 0.05) with L1 the
    higher luminance. The text color with the higher ratio wins.

    Parameters
    ----------
    background
        Any color that matplotlib accepts, or an R color name.
    dark, light
        The two text colors to choose between.

    Returns
    -------
    str
        ``dark`` or ``light``.

    Examples
    --------
    >>> contrast_color("#08306B")
    'white'
    >>> contrast_color("#FFF7BC")
    'black'
    """
    try:
        _luminance(background)
    except (ValueError, TypeError):
        return dark
    if _contrast_ratio(background, light) > _contrast_ratio(background, dark):
        return light
    return dark


def r_label(value) -> str:
    """R's ``as.character()`` for a plotting label.

    R converts a numeric label with up to 15 significant digits and no
    trailing zeros, so ``-1`` prints as "-1" and not "-1.0", and ``0`` as "0"
    and not "0.0". Python's ``str()`` does the opposite for floats, which
    shows up on all color legends.
    """
    if isinstance(value, str):
        return value
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        if np.isnan(value):
            return "NA"
        out = "%.15g" % float(value)
        return "0" if out == "-0" else out
    return str(value)


def _mathtext(s) -> str:
    """corrplot's plotmath escape: a leading ``:``, ``=`` or ``$``.

    R parses the remainder as a plotmath expression;
    :func:`corrplotpy.plotmath.plotmath_to_mathtext` translates it into
    matplotlib mathtext.
    """
    s = str(s)
    if is_plotmath(s):
        return plotmath_to_mathtext(s)
    # a bare $ in a name would start mathtext in matplotlib
    return s.replace("$", r"\$")


def _adj_to_align(adj, srt: float):
    """Map R's ``adj`` to matplotlib alignment with anchored rotation."""
    if adj is None:
        adj = (0.5, 0.5)
    a0 = adj[0] if len(adj) > 0 else 0.5
    a1 = adj[1] if len(adj) > 1 else 0.5
    ha = {0: "left", 0.5: "center", 1: "right"}.get(a0, "center")
    va = {0: "baseline", 0.5: "center_baseline", 1: "top"}.get(a1, "center_baseline")
    return ha, va, "anchor"
