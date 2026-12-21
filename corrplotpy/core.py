"""The ``corrplot()`` function.

A port of ``R/corrplot.R`` from corrplot 0.95 that follows the sequence of
the R source, with Python-side validation and matplotlib rendering in place
of R's base graphics. Argument names are
R's with dots replaced by underscores, defaults are R's defaults, and the
drawing order is R's drawing order, so a plot built here has the same layers
in the same sequence as the R original.
"""

from __future__ import annotations

import math
import warnings
from typing import Any, Sequence

import numpy as np

from ._rbase import RCanvas, contrast_color, root_figure
from .colors import COL1, COL2, assign_color
from .legend import colorlegend
from .order import corrMatOrder
from .rect import corrRect_hclust
from .result import CorrplotResult

__all__ = ["corrplot"]

METHODS = ("circle", "square", "ellipse", "number", "shade", "color", "pie")
TYPES = ("full", "lower", "upper")
ORDERS = ("original", "AOE", "FPC", "hclust", "alphabet")
INSIG = ("pch", "p-value", "blank", "n", "label_sig")
PLOTCI = ("n", "square", "circle", "rect")
ADDSHADE = ("negative", "positive", "all")

# R's par('csi'): height of one margin line, in inches, at pointsize 12.
_CSI_AT_PS12 = 0.2
NA_LABEL_MAX_CHARS = 2


def _match_arg(value, choices, name):
    """R's ``match.arg``: accept an exact choice, error otherwise."""
    if isinstance(value, (list, tuple)):
        value = value[0]
    if value not in choices:
        raise ValueError("%s must be one of %s; got %r" %
                         (name, ", ".join(repr(c) for c in choices), value))
    return value


TL_POS = ("lt", "ld", "td", "d", "l", "n")
CL_POS = ("r", "b", "n")


def _as_color_list(col) -> list:
    """The palette as a list of colors.

    A single color, given as a string or as an RGB(A) tuple of numbers, is
    a palette of one color, which R also accepts. A sequence is taken as
    given. All entries must be colors that matplotlib or R accepts.

    A matplotlib colormap, given as a ``Colormap`` or as a registered
    name that is not itself a color (``'viridis'``, ``'cividis'``), is
    sampled at 200 colors, the length of ``COL2('RdBu', 200)``.
    """
    import matplotlib
    from matplotlib.colors import Colormap, is_color_like

    from ._rbase import _col

    if isinstance(col, str) and not is_color_like(_col(col)):
        if col in matplotlib.colormaps:
            col = matplotlib.colormaps[col]
    if isinstance(col, Colormap):
        col = [matplotlib.colors.to_hex(col(i / 199.0)) for i in range(200)]
    elif isinstance(col, str):
        col = [col]
    elif (isinstance(col, (tuple, list)) and 3 <= len(col) <= 4
          and all(isinstance(v, (int, float)) for v in col)):
        col = [tuple(col)]
    from matplotlib.colors import to_hex

    col = list(col)
    if not col:
        raise ValueError("col must contain at least one color")
    out = []
    for c in col:
        if not is_color_like(_col(c)):
            raise ValueError("col contains a value that is not a color: %r"
                             % (c,))
        # a tuple becomes a hex string, so the palette is a list of strings
        # throughout; a string stays as given, so R's codes stay R's
        out.append(c if isinstance(c, str) else to_hex(c, keep_alpha=True))
    return out


def _number(name, value, positive=False, nonneg=False, whole=False):
    """A numeric argument as a float, with a plain message when it is not."""
    if isinstance(value, (bool, str, bytes)) or value is None:
        raise ValueError("%s must be a number; got %r" % (name, value))
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise ValueError("%s must be a number; got %r" % (name, value)) from None
    if not np.isfinite(v):
        raise ValueError("%s must be a finite number; got %r" % (name, value))
    if positive and v <= 0:
        raise ValueError("%s must be a positive number; got %r" % (name, value))
    if nonneg and v < 0:
        raise ValueError("%s must not be negative; got %r" % (name, value))
    if whole and not v.is_integer():
        raise ValueError("%s must be a whole number; got %r" % (name, value))
    return v


def _validate_figure(figsize, pointsize, mar):
    """Reject figure settings that would fail inside matplotlib.

    Returns the settings as floats, so the drawing code uses the values that
    were checked.
    """
    try:
        if any(isinstance(v, (str, bytes, bool)) for v in figsize):
            raise TypeError
        w, h = (float(v) for v in figsize)
    except (TypeError, ValueError):
        raise ValueError("figsize must be (width, height) in inches; got %r"
                         % (figsize,)) from None
    if not (np.isfinite(w) and np.isfinite(h) and w > 0 and h > 0):
        raise ValueError("figsize must be two positive numbers; got %r"
                         % (figsize,))
    pointsize = _number("pointsize", pointsize, positive=True)
    try:
        if any(isinstance(v, (str, bytes, bool)) for v in mar):
            raise TypeError
        margins = [float(v) for v in mar]
    except (TypeError, ValueError):
        raise ValueError("mar must be four numbers of lines, as in R's "
                         "par(mar=); got %r" % (mar,)) from None
    if len(margins) != 4 or not all(np.isfinite(v) and v >= 0 for v in margins):
        raise ValueError("mar must be four finite numbers of lines, none "
                         "negative, as in R's par(mar=); got %r" % (mar,))
    return (w, h), pointsize, tuple(margins)


def _validate_inputs(corr, order, addrect, col_lim, tl_pos, cl_pos, sig_level,
                     win_asp, p_mat, lowCI_mat, uppCI_mat, plotCI, cl_ratio,
                     tl_cex, number_cex) -> None:
    """Reject inputs that would fail later with an unclear message.

    R's corrplot accepts several of these and fails inside its drawing
    code. The port checks them here and names the argument.
    """
    n, m = corr.shape
    if n == 0 or m == 0:
        raise ValueError("corr has no cells: its shape is %s" % (corr.shape,))
    if np.isinf(corr).any():
        raise ValueError("corr contains an infinite value; use NaN for a "
                         "missing cell")
    if n != m and (order != "original" or addrect is not None):
        raise ValueError("order and addrect require a square matrix; corr "
                         "is %d by %d" % (n, m))

    if col_lim is not None:
        try:
            lo, hi = float(col_lim[0]), float(col_lim[1])
        except (TypeError, ValueError, IndexError):
            raise ValueError("col_lim must be a pair of numbers (low, high)") \
                from None
        if len(col_lim) != 2 or not (np.isfinite(lo) and np.isfinite(hi)):
            raise ValueError("col_lim must be a pair of finite numbers")
        if hi <= lo:
            raise ValueError("col_lim must satisfy low < high; got %r"
                             % (col_lim,))

    if not (tl_pos is None or isinstance(tl_pos, bool) or tl_pos in TL_POS):
        raise ValueError("tl_pos must be one of %s, True, False or None; "
                         "got %r" % (", ".join(repr(t) for t in TL_POS), tl_pos))
    if not (cl_pos is None or isinstance(cl_pos, bool) or cl_pos in CL_POS):
        raise ValueError("cl_pos must be one of %s, True, False or None; "
                         "got %r" % (", ".join(repr(c) for c in CL_POS), cl_pos))

    # corrplot's documentation uses sig_level = -1 with insig='p-value' to
    # print all p-values, so a negative level is allowed; above 1 is not.
    levels = np.atleast_1d(np.asarray(sig_level, dtype=float))
    if levels.size not in (1, 3) or np.any(~np.isfinite(levels)) \
            or np.any(levels > 1):
        raise ValueError("sig_level must be one probability, or three for "
                         "insig='label_sig', each at most 1 (a negative "
                         "value marks all cells significant); got %r"
                         % (sig_level,))

    for name, value in (("win_asp", win_asp), ("cl_ratio", cl_ratio),
                        ("tl_cex", tl_cex), ("number_cex", number_cex)):
        if not np.isfinite(value) or value <= 0:
            raise ValueError("%s must be a positive number; got %r"
                             % (name, value))

    for name, mat in (("p_mat", p_mat), ("lowCI_mat", lowCI_mat),
                      ("uppCI_mat", uppCI_mat)):
        if mat is None:
            continue
        values = np.asarray(getattr(mat, "values", mat), dtype=float)
        shape = values.shape
        if shape != corr.shape:
            raise ValueError("%s must have the shape of corr, %s; got %s"
                             % (name, corr.shape, shape))
        if np.any(np.isnan(values) & ~np.isnan(corr)):
            raise ValueError("%s has NaN where corr has a value; the cells "
                             "that are shown need a value in %s" % (name, name))
        drawn = values[~np.isnan(corr)]
        if not np.all(np.isfinite(drawn)):
            raise ValueError("%s has an infinite value where corr has a "
                             "value" % name)
        if name == "p_mat" and np.any((drawn < 0) | (drawn > 1)):
            raise ValueError("p_mat must contain p-values between 0 and 1; got "
                             "values from %g to %g" % (drawn.min(), drawn.max()))
    if lowCI_mat is not None and uppCI_mat is not None:
        low = np.asarray(getattr(lowCI_mat, "values", lowCI_mat), dtype=float)
        upp = np.asarray(getattr(uppCI_mat, "values", uppCI_mat), dtype=float)
        both = ~np.isnan(corr) & ~np.isnan(low) & ~np.isnan(upp)
        if np.any(low[both] > upp[both]):
            raise ValueError("lowCI_mat must not exceed uppCI_mat in any "
                             "drawn cell")
    if plotCI != "n" and (lowCI_mat is None or uppCI_mat is None):
        raise ValueError("plotCI=%r requires both lowCI_mat and uppCI_mat"
                         % plotCI)

    if addrect is not None:
        if order != "hclust":
            pass  # R ignores addrect without hclust; so does the port
        elif not float(addrect).is_integer() or not (1 <= int(addrect) <= n):
            raise ValueError("addrect must be a whole number between 1 and "
                             "the number of variables, %d; got %r"
                             % (n, addrect))


def _as_matrix(corr):
    """Split an array or DataFrame into values, row names and column names."""
    if hasattr(corr, "values") and hasattr(corr, "index"):
        return (np.array(corr.values, dtype=float),
                [str(v) for v in corr.index],
                [str(v) for v in corr.columns])
    arr = np.array(corr, dtype=float)
    if arr.ndim != 2:
        raise ValueError("corr must be a two-dimensional array or a DataFrame; "
                         "got an array with %d dimension(s)" % arr.ndim)
    return arr, None, None


def _r_format(x: float, digits: int) -> str:
    """R's ``format(round(x, digits), nsmall = digits)``."""
    v = round(float(x), digits)
    if v == 0:
        v = 0.0
    return "%.*f" % (digits, v)


def _r_num2str(x: float) -> str:
    """R's ``as.character()`` for a double: shortest form, 15 significant digits."""
    s = "%.15g" % float(x)
    if s == "-0":
        s = "0"
    return s


def _symbol_widths(method: str, values) -> np.ndarray:
    """Width of the symbol in each cell, in cell units.

    A full cell is 1.0. The numbers follow the geometry that corrplot
    draws: the circle has the diameter 0.9 * sqrt(|r|), the square has the
    side sqrt(|r|), and the color and the shade fill the cell.
    """
    v = np.abs(np.asarray(values, dtype=float))
    if method == "circle":
        return 0.9 * np.sqrt(v)
    if method == "square":
        return np.sqrt(v)
    if method == "ellipse":
        return np.full(v.shape, 0.85)
    if method == "pie":
        return np.full(v.shape, 0.85)
    return np.ones(v.shape)


def corrplot(
    corr,
    method: str = "circle",
    type: str = "full",
    col=None,
    col_lim=None,
    is_corr: bool = True,
    bg: str = "white",
    title: str = "",
    add: bool = False,
    diag: bool = True,
    outline=False,
    mar: Sequence[float] = (0, 0, 0, 0),

    addgrid_col=None,
    addCoef_col=None,
    addCoefasPercent: bool = False,

    order: str = "original",
    hclust_method: str = "complete",
    addrect=None,
    rect_col: str = "black",
    rect_lwd: float = 2,

    tl_pos=None,
    tl_cex: float = 1,
    tl_col: str = "red",
    tl_offset: float = 0.4,
    tl_srt: float = 90,
    tl_srt_row: float = 0,

    cl_pos=None,
    cl_length=None,
    cl_cex: float = 0.8,
    cl_ratio: float = 0.15,
    cl_align_text: str = "c",
    cl_offset: float = 0.5,

    number_cex: float = 1,
    number_font: int = 2,
    number_digits=None,

    addshade: str = "negative",
    shade_lwd: float = 1,
    shade_col: str = "white",

    transKeepSign: bool = True,

    p_mat=None,
    sig_level=0.05,
    insig: str = "pch",
    pch=4,
    pch_col: str = "black",
    pch_cex: float = 3,

    plotCI: str = "n",
    lowCI_mat=None,
    uppCI_mat=None,
    na_label: str = "?",
    na_label_col: str = "black",
    win_asp: float = 1,

    ax=None,
    figsize=(7.0, 7.0),
    pointsize: float = 12.0,
    font_family=None,
    eigen_sign: str = "lapack",
) -> CorrplotResult:
    """Draw a correlation matrix.

    R equivalent: ``corrplot(corr, method, type, ...)``. All R arguments are
    present under their R names with dots replaced by underscores, followed by
    six Python-only arguments. ``ax``, ``figsize``, ``pointsize``,
    ``font_family`` and ``eigen_sign`` stand in for R's device and ``par()``
    settings; ``tl_srt_row`` turns the row labels, which R keeps horizontal.

    Parameters
    ----------
    corr
        Correlation matrix as a 2-D array or a pandas DataFrame. Must be
        square unless ``order='original'``. Use ``is_corr=False`` for a
        general matrix.
    method
        Glyph drawn in each cell: ``'circle'``, ``'square'``, ``'ellipse'``,
        ``'number'``, ``'shade'``, ``'color'`` or ``'pie'``. Circle and square
        areas are proportional to the absolute value.
    type
        ``'full'``, ``'lower'`` or ``'upper'``.
    col
        Sequence of colors spread uniformly over ``col_lim``. Defaults to
        ``COL2('RdBu', 200)`` for correlation matrices, and for a general
        matrix to ``COL1('YlOrBr', 200)`` when the values do not straddle zero.
        A matplotlib colormap, as an object or a registered name such as
        ``'viridis'`` or ``'cividis'``, is sampled at 200 colors. In R the
        viridisLite package has the same colormaps.
    col_lim
        ``(lo, hi)`` interval mapped onto ``col``. Defaults to ``(-1, 1)``
        when ``is_corr`` is true, otherwise to the range of the data.
    is_corr
        Whether ``corr`` is a correlation matrix. When false the values may be
        any numbers and the color scale is rescaled.
    bg
        Cell background color.
    title
        Plot title.
    add
        Draw on top of an existing plot. Requires ``ax``.
    diag
        Whether to show the diagonal.
    outline
        ``False``, ``True`` (black outline) or a color name for the glyph
        border.
    mar
        Margins as ``(bottom, left, top, right)`` in lines of text, as in R's
        ``par(mar=)``. Use something like ``(0, 0, 2, 0)`` to make room for a
        title.
    addgrid_col
        Grid color. Defaults to no grid for ``method='color'`` and
        ``'shade'``, and to grey otherwise.
    addCoef_col
        Color for coefficients printed on top of the glyphs. ``None`` omits
        them. Ignored when ``method='number'``. ``'auto'`` is not in R;
        ``'auto'`` prints each number in black or white, whichever has the
        higher contrast ratio with the color under the number, so a number
        on a dark cell stays readable.
    addCoefasPercent
        Print coefficients as percentages, dropping the decimal point.
    order
        ``'original'``, ``'AOE'`` (angular order of eigenvectors), ``'FPC'``
        (first principal component), ``'hclust'`` or ``'alphabet'``.
    hclust_method
        Linkage for ``order='hclust'``: ``'complete'``, ``'ward'``,
        ``'ward.D'``, ``'ward.D2'``, ``'single'``, ``'average'``,
        ``'mcquitty'``, ``'median'`` or ``'centroid'``.
    addrect
        Number of clusters to outline; only for ``order='hclust'``. With
        ``type='full'`` each outline is the rectangle that R draws. With
        ``type='upper'`` or ``type='lower'``, where R draws nothing, each
        outline is a stepped triangle that follows the shown cells.
    rect_col, rect_lwd
        Color and line width of those outlines.
    tl_pos
        Text label position: ``'lt'``, ``'ld'``, ``'td'``, ``'d'``, ``'l'`` or
        ``'n'``. ``None`` picks the default for the ``type``. ``False`` is
        treated as ``'n'``.
    tl_cex, tl_col, tl_offset, tl_srt
        Size, color, offset and rotation of the text labels. ``tl_srt``
        rotates the column names, as it does in R.
    tl_srt_row
        Rotation of the row names, in degrees. R has no such argument and
        always draws the row names horizontal, which is the default here.
        The two sets of names then take an angle each.
    cl_pos
        Color legend position: ``'r'``, ``'b'`` or ``'n'``. ``None`` picks the
        default for the ``type``; ``False`` is treated as ``'n'``.
    cl_length
        Number of legend tick labels. Defaults to 11 for palettes longer than
        20 colors.
    cl_cex, cl_ratio, cl_align_text, cl_offset
        Legend text size, bar width as a fraction of the plot, label
        alignment (``'l'``, ``'c'`` or ``'r'``) and label offset.
    number_cex, number_font, number_digits
        Size, R font code and decimal places for printed coefficients.
        ``number_digits`` defaults to 0 with ``addCoefasPercent``, else 2.
    addshade
        For ``method='shade'``: ``'negative'``, ``'positive'`` or ``'all'``.
    shade_lwd, shade_col
        Width and color of the shading lines.
    transKeepSign
        Keep the sign when rescaling a general matrix that straddles zero.
    p_mat
        Matrix of p-values, same shape as ``corr``.
    sig_level
        Significance cutoff, or a sequence of cutoffs with
        ``insig='label_sig'``.
    insig
        How to mark insignificant cells: ``'pch'``, ``'p-value'``, ``'blank'``,
        ``'n'`` or ``'label_sig'`` (which instead marks the significant ones).
    pch, pch_col, pch_cex
        Symbol, color and size used by ``insig='pch'`` and ``'label_sig'``.
        Two additions to R for ``'label_sig'``: when a number is printed in
        the cell (``method='number'`` or ``addCoef_col``), the marks move
        up so the number stays readable, and ``pch_col='auto'`` prints each
        mark in black or white by contrast with the color under the mark.
    plotCI
        Confidence interval display: ``'n'``, ``'square'``, ``'circle'`` or
        ``'rect'``.
    lowCI_mat, uppCI_mat
        Lower and upper confidence limits, required when ``plotCI`` is not
        ``'n'``.
    na_label
        ``'square'`` or a string of at most two characters, drawn in cells
        that are not a number.
    na_label_col
        Color of that label.
    win_asp
        Aspect ratio, supported only for ``method='circle'`` and
        ``'square'``.
    ax
        Existing matplotlib Axes to draw on. A new figure is created when
        omitted. Required when ``add=True``.
    figsize
        Size of the new figure, in inches.
    pointsize
        Device point size that ``cex = 1`` refers to, as in R's ``ps``.
    font_family
        Font family or list of families for all text in the plot. Defaults to a
        Helvetica-metric stack, which is what R's device measures with, so
        the label margins stay close to R's; the exact text extent depends
        on the installed font.
    eigen_sign
        Sign convention for ``order='AOE'`` and ``'FPC'``: ``'lapack'``
        reproduces R's behavior, ``'max_abs'`` and ``'sum'`` normalize the
        signs, which removes the reversal between LAPACK builds; a matrix
        with repeated eigenvalues can still order differently.

    Returns
    -------
    CorrplotResult
        Holds the reordered matrix (``.corr``), the plotted cell positions
        (``.corrPos``), the arguments needed by :func:`corrRect` (``.arg``),
        and the matplotlib ``.fig`` and ``.ax``.

    Examples
    --------
    >>> import numpy as np, pandas as pd
    >>> from corrplotpy import corrplot
    >>> rng = np.random.default_rng(1)
    >>> df = pd.DataFrame(rng.normal(size=(50, 5)), columns=list("abcde"))
    >>> res = corrplot(df.corr(), method="ellipse", order="AOE")
    >>> res.save("corr.png")  # doctest: +SKIP
    """
    import matplotlib.pyplot as plt

    method = _match_arg(method, METHODS, "method")
    type = _match_arg(type, TYPES, "type")
    order = _match_arg(order, ORDERS, "order")
    addshade = _match_arg(addshade, ADDSHADE, "addshade")
    insig = _match_arg(insig, INSIG, "insig")
    plotCI = _match_arg(plotCI, PLOTCI, "plotCI")

    corr, rownames, colnames = _as_matrix(corr)
    figsize, pointsize, mar = _validate_figure(figsize, pointsize, mar)
    for _name in ("tl_cex", "number_cex", "cl_cex", "pch_cex", "tl_offset",
                  "tl_srt", "tl_srt_row", "cl_ratio", "cl_offset", "win_asp",
                  "rect_lwd", "shade_lwd"):
        _number(_name, locals()[_name],
                positive=_name in ("tl_cex", "number_cex", "cl_cex",
                                   "pch_cex", "cl_ratio", "win_asp"),
                nonneg=_name in ("tl_offset", "rect_lwd", "shade_lwd"))
    cl_length = None if cl_length is None else int(
        _number("cl_length", cl_length, whole=True))
    if cl_length is not None and not 2 <= cl_length <= 10000:
        raise ValueError("cl_length must be between 2 and 10000; got %r"
                         % (cl_length,))
    if number_digits is not None:
        number_digits = int(_number("number_digits", number_digits,
                                    whole=True, nonneg=True))
    for _name in ("diag", "is_corr", "add", "addCoefasPercent", "transKeepSign"):
        if not isinstance(locals()[_name], (bool, np.bool_)):
            raise ValueError("%s must be True or False; got %r"
                             % (_name, locals()[_name]))
    if isinstance(number_font, bool) or number_font not in (1, 2, 3, 4):
        raise ValueError("number_font must be an R font code 1 (plain), 2 "
                         "(bold), 3 (italic), or 4 (bold italic); got %r"
                         % (number_font,))
    _validate_inputs(corr, order, addrect, col_lim, tl_pos, cl_pos,
                     sig_level, win_asp, p_mat, lowCI_mat, uppCI_mat,
                     plotCI, cl_ratio, tl_cex, number_cex)

    if win_asp != 1 and method not in ("circle", "square"):
        raise ValueError(
            "win_asp is supported only for method='circle' and "
            "method='square'")
    asp_rescale_factor = min(1.0, win_asp) / max(1.0, win_asp)

    if addgrid_col is None:
        addgrid_col = {"color": None, "shade": None}.get(method, "grey")

    if (not is_corr) and (not transKeepSign) and method in (
            "circle", "square", "ellipse", "shade", "pie"):
        raise ValueError("method should not be in ('circle', 'square', "
                         "'ellipse', 'shade', 'pie') when transKeepSign = False")

    # R sets diag(corr) to NA before computing c_min and c_max, so the
    # diagonal does not count when it is not drawn
    shown = corr.copy()
    if not diag and shown.shape[0] == shown.shape[1]:
        np.fill_diagonal(shown, np.nan)
    finite = shown[~np.isnan(shown)]
    if col_lim is not None:
        if np.any(finite < col_lim[0]) or np.any(finite > col_lim[1]):
            raise ValueError("color limits should cover matrix")

    if col_lim is None:
        if is_corr:
            col_lim = (-1.0, 1.0)
        elif finite.size == 0:
            raise ValueError("all values of corr are NaN; with is_corr=False "
                             "give col_lim=(low, high)")
        else:
            col_lim = (float(finite.min()), float(finite.max()))
    col_lim = (float(col_lim[0]), float(col_lim[1]))

    # A "special" scale is a signed one, where zero sits at the middle color.
    SpecialCorr = 0

    if is_corr:
        eps = np.finfo(float).eps ** 0.75
        if finite.size and (finite.min() < -1 - eps or finite.max() > 1 + eps):
            raise ValueError("corr has a value outside [-1, 1]; pass is_corr=False "
                             "for a matrix that is not a correlation matrix")
        SpecialCorr = 1
        if col_lim[0] < -1 or col_lim[1] > 1:
            raise ValueError("col_lim should be within the interval [-1, 1]")

    intercept, zoom = 0.0, 1.0

    if not is_corr and finite.size:
        c_max, c_min = float(finite.max()), float(finite.min())
        if col_lim[0] > c_min or col_lim[1] < c_max:
            raise ValueError("col_lim %s does not cover the values of the "
                             "matrix, [%g, %g]" % (col_lim, c_min, c_max))
        if col_lim[1] <= col_lim[0]:
            # a constant matrix with no col_lim lands here
            raise ValueError("the matrix is constant (all values are %g); "
                             "give col_lim=(low, high) with low < high so "
                             "that the colors have a scale" % c_min)
        if c_max > c_min and (col_lim[1] - col_lim[0]) / (c_max - c_min) > 2:
            warnings.warn("col_lim interval too wide, please set a suitable "
                          "value")

        if c_max <= 0 or c_min >= 0 or not transKeepSign:
            # all one sign: rescale to [0, 1]
            intercept = -col_lim[0]
            zoom = 1.0 / (col_lim[1] - col_lim[0])
        else:
            # straddles zero: keep the sign, rescale to [-1, 1]
            intercept = 0.0
            zoom = 1.0 / max(abs(col_lim[0]), abs(col_lim[1]))
            SpecialCorr = 1
        corr = (intercept + corr) * zoom

    col_lim2 = ((intercept + col_lim[0]) * zoom, (intercept + col_lim[1]) * zoom)
    int_ = intercept * zoom

    if col is None:
        if is_corr:
            col = COL2("RdBu", 200)
        elif col_lim[0] * col_lim[1] < 0:
            col = COL2("RdBu", 200)
        else:
            col = COL1("YlOrBr", 200)
    col = _as_color_list(col)

    n, m = corr.shape
    if rownames is None:
        rownames = [str(i + 1) for i in range(n)]
    if colnames is None:
        colnames = [str(j + 1) for j in range(m)]

    ord_ = np.arange(min(n, m))
    if order != "original":
        ord_ = corrMatOrder(corr, order=order, hclust_method=hclust_method,
                            names=rownames, eigen_sign=eigen_sign)
        corr = corr[np.ix_(ord_, ord_)]
        rownames = [rownames[i] for i in ord_]
        colnames = [colnames[i] for i in ord_]
        if p_mat is not None:
            p_mat = np.asarray(getattr(p_mat, "values", p_mat), dtype=float)
            p_mat = p_mat[np.ix_(ord_, ord_)]

    if p_mat is not None:
        p_mat = np.asarray(getattr(p_mat, "values", p_mat), dtype=float)

    # ------------------------------------------------------------------
    # which cells are drawn, and where
    # ------------------------------------------------------------------
    def apply_mat_filter(mat):
        """Set cells outside the requested triangle to infinity, as R does."""
        out = np.array(mat, dtype=float, copy=True)
        rows, cols = np.indices(out.shape)
        if type == "upper":
            out[rows > cols] = np.inf
        elif type == "lower":
            out[rows < cols] = np.inf
        if not diag:
            np.fill_diagonal(out, np.inf)
        return out

    def _column_major_indices(mask):
        """R's ``which(..., arr.ind = TRUE)``: column-major (row, col) pairs."""
        idx = [(i, j) for j in range(mask.shape[1])
               for i in range(mask.shape[0]) if mask[i, j]]
        return np.array(idx, dtype=int).reshape(-1, 2)

    def getPos_Dat(mat):
        """Positions, values and names of the cells that get drawn."""
        tmp = apply_mat_filter(mat)
        ind = _column_major_indices(np.isfinite(tmp))
        dat = np.array([tmp[i, j] for i, j in ind]) if len(ind) else np.array([])
        pos = np.empty_like(ind, dtype=float)
        if len(ind):
            pos[:, 0] = ind[:, 1] + 1
            pos[:, 1] = -(ind[:, 0] + 1) + 1 + n
        pos_name = [(colnames[j], rownames[i]) for i, j in ind]
        return pos, dat, pos_name

    def getPos_NAs(mat):
        """Positions of cells that are not a number."""
        tmp = apply_mat_filter(mat)
        ind = _column_major_indices(np.isnan(tmp))
        pos = np.empty_like(ind, dtype=float)
        if len(ind):
            pos[:, 0] = ind[:, 1] + 1
            pos[:, 1] = -(ind[:, 0] + 1) + 1 + n
        return pos

    Pos, DAT, PosName = getPos_Dat(corr)
    len_DAT = len(DAT)

    PosNA = getPos_NAs(corr) if (np.isnan(corr).any() and isinstance(na_label, str)) else None
    if PosNA is not None and len(PosNA) == 0:
        PosNA = None

    AllCoords = Pos if PosNA is None else np.vstack([Pos, PosNA])
    if len(AllCoords) == 0:
        raise ValueError("nothing to plot")

    n2, n1 = AllCoords[:, 1].max(), AllCoords[:, 1].min()
    nn = n2 - n1
    m2, m1 = AllCoords[:, 0].max(), AllCoords[:, 0].min()
    mm = max(1.0, m2 - m1)

    newrownames = rownames[int(n - n2):int(n + 1 - n1)]
    newcolnames = colnames[int(m1 - 1):int(m2)]

    col_fill = assign_color(DAT, col, bool(SpecialCorr))

    if tl_pos is False:
        tl_pos = "n"
    if tl_pos is None or tl_pos is True:
        tl_pos = {"full": "lt", "lower": "ld", "upper": "td"}[type]

    if cl_pos is False:
        cl_pos = "n"
    if cl_pos is None or cl_pos is True:
        cl_pos = {"full": "r", "lower": "b", "upper": "r"}[type]

    if outline is False:
        col_border = col_fill
    elif outline is True:
        col_border = "black"
    elif isinstance(outline, str):
        col_border = outline
    else:
        raise ValueError("outline must be True, False or a color; got %r" % (outline,))

    # ------------------------------------------------------------------
    # device set-up and R's iterative margin calculation
    # ------------------------------------------------------------------
    if add:
        if ax is None:
            raise ValueError("add=True needs an existing axes, pass ax=")
        fig = ax.figure
    else:
        if ax is None:
            fig = plt.figure(figsize=figsize)
            ax = fig.add_axes(_margin_rect(mar, figsize, pointsize))
        else:
            fig = ax.figure
        ax.set_axis_off()
        ax.set_aspect(win_asp, adjustable="box")

    canvas = RCanvas(ax, pointsize=pointsize, font_family=font_family)

    def plot_window(xlim, ylim):
        """R's ``plot.window(xlim, ylim, asp = win_asp)``.

        R keeps the plot region fixed and widens whichever coordinate range is
        relatively smaller until the aspect ratio is met, so the plot fills the
        device. matplotlib's default is the opposite, shrinking the axes box
        and leaving the limits alone, which puts the same content in a smaller
        area. Expanding the limits here reproduces R's placement.
        """
        pos = ax.get_position()
        # a subfigure has no get_size_inches(); the box in pixels divided
        # by the resolution is the size in inches for a figure as well
        box, dpi = ax.figure.bbox, root_figure(ax.figure).dpi
        fw, fh = box.width / dpi, box.height / dpi
        w_in, h_in = max(pos.width * fw, 1e-6), max(pos.height * fh, 1e-6)
        dx, dy = xlim[1] - xlim[0], ylim[1] - ylim[0]
        # user units per inch along x, large enough for both ranges to fit
        ux = max(dx / w_in, dy / (h_in * win_asp))
        Dx, Dy = w_in * ux, h_in * win_asp * ux
        cx, cy = (xlim[0] + xlim[1]) / 2.0, (ylim[0] + ylim[1]) / 2.0
        ax.set_xlim(cx - Dx / 2.0, cx + Dx / 2.0)
        ax.set_ylim(cy - Dy / 2.0, cy + Dy / 2.0)
        canvas.invalidate()

    if not add:
        plot_window((m1 - 0.5, m2 + 0.5), (n1 - 0.5, n2 + 0.5))

        xlabwidth = float(np.max(canvas.strwidth(newrownames, tl_cex)))
        ylabwidth = float(np.max(canvas.strwidth(newcolnames, tl_cex)))
        laboffset = canvas.strwidth("W", tl_cex) * tl_offset

        # tl_srt_row turns the row names. The horizontal space they need is
        # then the width times cos plus one line height times sin. At the
        # default of 0 degrees both terms give the width, as R computes it.
        row_cos = abs(math.cos(tl_srt_row * math.pi / 180))
        row_sin = abs(math.sin(tl_srt_row * math.pi / 180))

        xlim = (0.0, 0.0)
        ylim = (0.0, 0.0)
        for i in range(50):
            labheight = canvas.strheight("M", tl_cex)
            xlim = (m1 - 0.5 - laboffset
                    - (xlabwidth * row_cos + labheight * row_sin)
                    * (("l" in tl_pos) or ("d" in tl_pos)),
                    m2 + 0.5 + mm * cl_ratio * (cl_pos == "r")
                    + xlabwidth * abs(math.cos(tl_srt * math.pi / 180)) * ("d" in tl_pos))
            ylim = (n1 - 0.5 - nn * cl_ratio * (cl_pos == "b") - laboffset,
                    n2 + 0.5 + laboffset
                    + ylabwidth * abs(math.sin(tl_srt * math.pi / 180)) * ("t" in tl_pos)
                    + ylabwidth * abs(math.sin(tl_srt * math.pi / 180))
                    * (type == "lower") * ("d" in tl_pos))

            plot_window(xlim, ylim)

            x_tmp = float(np.max(canvas.strwidth(newrownames, tl_cex)))
            y_tmp = float(np.max(canvas.strwidth(newcolnames, tl_cex)))
            laboffset_tmp = canvas.strwidth("W", tl_cex) * tl_offset

            # R stops when the widths stop growing, a one-sided test. The
            # port keeps R's test so that the two layouts iterate alike.
            if max(x_tmp - xlabwidth, y_tmp - ylabwidth,
                   laboffset_tmp - laboffset) < 1e-3:
                break
            xlabwidth, ylabwidth, laboffset = x_tmp, y_tmp, laboffset_tmp

        xlim = (xlim[0] - (xlim[1] - xlim[0]) * 0.01,
                xlim[1] + (xlim[1] - xlim[0]) * 0.01)
        ylim = (ylim[0] - (ylim[1] - ylim[0]) * 0.01,
                ylim[1] + (ylim[1] - ylim[0]) * 0.01)
        plot_window(xlim, ylim)

    laboffset = canvas.strwidth("W", tl_cex) * tl_offset

    # ------------------------------------------------------------------
    # cell backgrounds
    # ------------------------------------------------------------------
    canvas.symbols_rectangles(Pos, np.ones(len_DAT), np.ones(len_DAT),
                              fg=bg, bg=bg)

    # ------------------------------------------------------------------
    # glyphs
    # ------------------------------------------------------------------
    if method == "circle" and plotCI == "n":
        canvas.symbols_circles(
            Pos, asp_rescale_factor * 0.9 * np.abs(DAT) ** 0.5 / 2,
            fg=col_border, bg=col_fill)

    if method == "ellipse" and plotCI == "n":
        canvas.polygon(_ellipse_vertices(DAT, Pos), border=col_border,
                       col=col_fill)

    if number_digits is None:
        number_digits = 0 if addCoefasPercent else 2
    if number_digits != int(number_digits) or number_digits < 0:
        raise ValueError("number_digits must be a non-negative whole number")
    number_digits = int(number_digits)

    if method == "number" and plotCI == "n":
        x = (DAT - int_) * (100 if addCoefasPercent else 1) / zoom
        canvas.text(Pos[:, 0], Pos[:, 1],
                    [_r_format(v, number_digits) for v in x],
                    col=list(col_fill), cex=number_cex, font=number_font)

    if PosNA is not None and len(PosNA) > 0:
        if na_label == "square":
            canvas.symbols_squares(PosNA, np.ones(len(PosNA)),
                                   fg=na_label_col, bg=na_label_col)
        elif 1 <= len(na_label) <= NA_LABEL_MAX_CHARS:
            canvas.symbols_squares(PosNA, np.ones(len(PosNA)), fg=bg, bg=bg)
            canvas.text(PosNA[:, 0], PosNA[:, 1], na_label, col=na_label_col,
                        cex=number_cex, font=number_font)
        else:
            raise ValueError("na_label can have at most %d characters"
                             % NA_LABEL_MAX_CHARS)

    if method == "pie" and plotCI == "n":
        canvas.symbols_circles(Pos, np.repeat(0.5 * 0.85, len_DAT),
                               fg=col_border, bg=None)
        canvas.polygon(_pie_vertices(DAT, Pos), border="black", col=col_fill)

    if method == "shade" and plotCI == "n":
        canvas.symbols_squares(Pos, np.ones(len_DAT), fg=addgrid_col, bg=col_fill)
        seg = _shade_segments(Pos, DAT, addshade)
        if len(seg):
            canvas.segments(seg[:, 0], seg[:, 1], seg[:, 2], seg[:, 3],
                            col=shade_col, lwd=shade_lwd)

    if method == "square" and plotCI == "n":
        canvas.symbols_squares(Pos, asp_rescale_factor * np.abs(DAT) ** 0.5,
                               fg=col_border, bg=col_fill)

    if method == "color" and plotCI == "n":
        canvas.symbols_squares(Pos, np.ones(len_DAT), fg=col_border, bg=col_fill)

    # grid
    canvas.symbols_rectangles(AllCoords, np.ones(len(AllCoords)),
                              np.ones(len(AllCoords)), fg=addgrid_col, bg=None)

    # ------------------------------------------------------------------
    # confidence intervals
    # ------------------------------------------------------------------
    if plotCI != "n":
        if lowCI_mat is None or uppCI_mat is None:
            raise ValueError("plotCI requires both lowCI_mat and uppCI_mat")
        lowCI = np.asarray(getattr(lowCI_mat, "values", lowCI_mat), dtype=float)
        uppCI = np.asarray(getattr(uppCI_mat, "values", uppCI_mat), dtype=float)
        if order != "original":
            lowCI = lowCI[np.ix_(ord_, ord_)]
            uppCI = uppCI[np.ix_(ord_, ord_)]

        pos_lowNew, lowNew, _ = getPos_Dat(lowCI)
        pos_uppNew, uppNew, _ = getPos_Dat(uppCI)

        k1 = np.abs(uppNew) > np.abs(lowNew)
        bigabs = np.where(k1, uppNew, lowNew)
        smallabs = np.where(k1, lowNew, uppNew)
        sig = np.sign(uppNew * lowNew)

        # R indexes col[ceiling((v + 1) * length(col) / 2)], one-based. For
        # v = -1 that is index 0, which R reads as no color at all; the port
        # clamps to the first color, so a limit of exactly -1 is drawn.
        def _ci_color(values):
            idx = np.ceil((values + 1) * len(col) / 2).astype(int) - 1
            idx = np.clip(idx, 0, len(col) - 1)
            return np.array(col, dtype=object)[idx]

        color_bigabs = _ci_color(bigabs)
        color_smallabs = _ci_color(smallabs)

        if plotCI == "circle":
            canvas.symbols_circles(
                pos_uppNew, 0.95 * np.abs(bigabs) ** 0.5 / 2,
                fg=list(np.where(sig > 0, col_fill, color_bigabs)),
                bg=list(np.where(sig > 0, col_fill, color_bigabs)))
            canvas.symbols_circles(
                pos_lowNew, 0.95 * np.abs(smallabs) ** 0.5 / 2,
                fg=list(np.where(sig > 0, col_fill, color_smallabs)),
                bg=list(np.where(sig > 0, bg, color_smallabs)))

        if plotCI == "square":
            canvas.symbols_squares(
                pos_uppNew, np.abs(bigabs) ** 0.5,
                fg=list(np.where(sig > 0, col_fill, color_bigabs)),
                bg=list(np.where(sig > 0, col_fill, color_bigabs)))
            canvas.symbols_squares(
                pos_lowNew, np.abs(smallabs) ** 0.5,
                fg=list(np.where(sig > 0, col_fill, color_smallabs)),
                bg=list(np.where(sig > 0, bg, color_smallabs)))

        if plotCI == "rect":
            rect_width = 0.25
            canvas.rect(pos_uppNew[:, 0] - rect_width,
                        pos_uppNew[:, 1] + smallabs / 2,
                        pos_uppNew[:, 0] + rect_width,
                        pos_uppNew[:, 1] + bigabs / 2,
                        col=list(col_fill), border=list(col_fill))
            canvas.segments(pos_lowNew[:, 0] - rect_width,
                            pos_lowNew[:, 1] + DAT / 2,
                            pos_lowNew[:, 0] + rect_width,
                            pos_lowNew[:, 1] + DAT / 2, col="black", lwd=1)
            canvas.segments(pos_uppNew[:, 0] - rect_width,
                            pos_uppNew[:, 1] + uppNew / 2,
                            pos_uppNew[:, 0] + rect_width,
                            pos_uppNew[:, 1] + uppNew / 2, col="black", lwd=1)
            canvas.segments(pos_lowNew[:, 0] - rect_width,
                            pos_lowNew[:, 1] + lowNew / 2,
                            pos_lowNew[:, 0] + rect_width,
                            pos_lowNew[:, 1] + lowNew / 2, col="black", lwd=1)
            canvas.segments(pos_lowNew[:, 0] - 0.5, pos_lowNew[:, 1],
                            pos_lowNew[:, 0] + 0.5, pos_lowNew[:, 1],
                            col="grey70", lwd=1, linestyle=(0, (1, 3)))

    # ------------------------------------------------------------------
    # printed coefficients
    # ------------------------------------------------------------------
    if addCoef_col is not None and method != "number":
        vals = (DAT - int_) * (100 if addCoefasPercent else 1) / zoom
        labels = [_r_format(v, number_digits) for v in vals]
        number_col = addCoef_col
        if isinstance(addCoef_col, str) and addCoef_col.lower() == "auto":
            # The number sits on the symbol when the symbol is wider than
            # the number, and on the cell background when it is not.
            widths = _symbol_widths(method, DAT)
            number_col = [
                contrast_color(fill if widths[i] >= canvas.strwidth(
                    labels[i], number_cex) else bg)
                for i, fill in enumerate(col_fill)]
        canvas.text(Pos[:, 0], Pos[:, 1], labels,
                    col=number_col, cex=number_cex, font=number_font)

    # ------------------------------------------------------------------
    # significance marks
    # ------------------------------------------------------------------
    pNew = None
    pos_pNew = np.empty((0, 2))
    if p_mat is not None:
        pos_pNew, pNew, _ = getPos_Dat(p_mat)

    if p_mat is not None and pNew is not None and insig != "n":
        sig_levels = np.atleast_1d(np.asarray(sig_level, dtype=float))

        if insig == "label_sig":
            mark = pch if isinstance(pch, str) else "*"
            # R draws the marks at the cell center, over any printed
            # number. The port moves the marks up when a number is printed,
            # and pch_col='auto' picks black or white by contrast, as
            # addCoef_col='auto' does for the numbers.
            numbers_shown = method == "number" or addCoef_col is not None
            mark_dy = 0.25 if numbers_shown else 0.0
            mark_auto = isinstance(pch_col, str) and pch_col.lower() == "auto"
            if mark_auto and len(pos_pNew) != len(Pos):
                raise ValueError("pch_col='auto' needs p_mat with the shape "
                                 "of corr")

            def place_points(locs, point):
                if len(locs):
                    color: Any
                    if mark_auto:
                        widths = _symbol_widths(method, DAT)
                        # a mark wider than the cell still sits on the
                        # symbol when the symbol fills the cell
                        text_w = min(canvas.strwidth(point, pch_cex), 1.0)
                        color = [contrast_color(col_fill[i] if widths[i] >= text_w
                                                else bg) for i in locs]
                    else:
                        color = pch_col
                    canvas.text(pos_pNew[locs, 0], pos_pNew[locs, 1] + mark_dy,
                                point, col=color, cex=pch_cex)

            if len(sig_levels) == 1:
                place_points(np.where(pNew < sig_levels[0])[0], mark)
            else:
                n_lev = len(sig_levels)  # R's variable is named l
                for i in range(1, n_lev + 1):
                    it = n_lev + 1 - i
                    pch_tmp = mark * i
                    if i == n_lev:
                        locs = np.where(pNew < sig_levels[it - 1])[0]
                    else:
                        locs = np.where((pNew < sig_levels[it - 1])
                                        & (pNew > sig_levels[it - 2]))[0]
                    place_points(locs, pch_tmp)
        else:
            ind_p = np.where(pNew > sig_levels[0])[0]
            if len(ind_p):
                if insig == "pch":
                    canvas.points(pos_pNew[ind_p, 0], pos_pNew[ind_p, 1],
                                  pch=pch, col=pch_col, cex=pch_cex, lwd=2)
                elif insig == "p-value":
                    canvas.text(pos_pNew[ind_p, 0], pos_pNew[ind_p, 1],
                                [_r_num2str(round(v, number_digits))
                                 for v in pNew[ind_p]], col=pch_col)
                elif insig == "blank":
                    canvas.symbols_squares(pos_pNew[ind_p], np.ones(len(ind_p)),
                                           fg=addgrid_col, bg=bg)

    # ------------------------------------------------------------------
    # color legend
    # ------------------------------------------------------------------
    if cl_pos != "n":
        colRange = assign_color(np.array(col_lim2), col, bool(SpecialCorr))
        ind1 = col.index(colRange[0])
        ind2 = col.index(colRange[1])
        colbar = col[ind1:ind2 + 1] if ind2 >= ind1 else col[ind1:ind2 - 1:-1]

        if cl_length is None:
            cl_length = 11 if len(colbar) > 20 else len(colbar) + 1

        legend_values = np.linspace(col_lim[0], col_lim[1], int(cl_length))

        if cl_pos == "r":
            vertical = True
            leg_xlim = (m2 + 0.5 + mm * 0.02, m2 + 0.5 + mm * cl_ratio)
            leg_ylim = (n1 - 0.5, n2 + 0.5)
        else:
            vertical = False
            leg_xlim = (m1 - 0.5, m2 + 0.5)
            leg_ylim = (n1 - 0.5 - nn * cl_ratio, n1 - 0.5 - nn * 0.02)

        colorlegend(colbar=colbar,
                    labels=[_r_num2str(round(float(v), 2))
                            for v in legend_values],
                    offset=cl_offset, ratio_colbar=0.3, cex=cl_cex,
                    xlim=leg_xlim, ylim=leg_ylim, vertical=vertical,
                    align=cl_align_text, canvas=canvas)

    # ------------------------------------------------------------------
    # variable names and title
    # ------------------------------------------------------------------
    if tl_pos != "n":
        cols_range = np.arange(m1, m2 + 1)
        rows_desc = np.arange(n2, n1 - 1, -1)
        pos_xlabel = np.column_stack([cols_range,
                                      np.repeat(n2 + 0.5 + laboffset, len(cols_range))])
        pos_ylabel = np.column_stack([np.repeat(m1 - 0.5, len(rows_desc)), rows_desc])

        if tl_pos == "td":
            if type != "upper":
                raise ValueError("tl_pos='td' requires type='upper'")
            pos_ylabel = np.column_stack([np.arange(m1, m1 + nn + 1) - 0.5, rows_desc])

        if tl_pos == "ld":
            if type != "lower":
                raise ValueError("tl_pos='ld' requires type='lower'")
            pos_xlabel = np.column_stack(
                [cols_range, np.arange(n2, n2 - mm - 1, -1) + 0.5 + laboffset])

        if tl_pos == "d":
            pos_ylabel = np.column_stack([np.arange(m1, m1 + nn + 1) - 0.5, rows_desc])
            pos_ylabel = pos_ylabel[:min(n, m)]
            canvas.symbols_squares(
                np.column_stack([pos_ylabel[:, 0] + 0.5, pos_ylabel[:, 1]]),
                np.ones(len(pos_ylabel)), fg=addgrid_col, bg=bg)
            canvas.text(pos_ylabel[:, 0] + 0.5, pos_ylabel[:, 1],
                        newcolnames[:min(n, m)], col=tl_col, cex=tl_cex)
        else:
            if tl_pos != "l":
                canvas.text(pos_xlabel[:, 0], pos_xlabel[:, 1], newcolnames,
                            srt=tl_srt,
                            adj=(0.5, 0) if tl_srt == 0 else (0, 0),
                            col=tl_col, cex=tl_cex)
            canvas.text(pos_ylabel[:, 0], pos_ylabel[:, 1], newrownames,
                        col=tl_col, cex=tl_cex, pos=2, offset=tl_offset,
                        srt=tl_srt_row)

    if title:
        # R's title() draws main in the top margin, cex 1.2, and does not
        # clip it to the plot region. The port centers the title in the top
        # margin band; with a band narrower than one line it sits half a
        # line above the axes and overlaps the empty strip above the labels,
        # which is where R puts it with mar = c(0, 0, 1, 0).
        csi = _CSI_AT_PS12 * (pointsize / 12.0)
        fig_h = fig.bbox.height / root_figure(fig).dpi
        band = mar[2] * csi / fig_h
        if mar[2] == 0 and not add:
            warnings.warn("title needs a top margin; the default mar puts it "
                          "outside the figure, as R does. Use mar=(0, 0, 1, 0).",
                          stacklevel=2)
        box = ax.get_position()
        y = box.y1 + max(band / 2.0, 0.5 * csi / fig_h)
        fig.text((box.x0 + box.x1) / 2.0, y, title, ha="center", va="center",
                 fontsize=pointsize * 1.2, fontweight="bold",
                 family=canvas.font_family, clip_on=False)

    # grid line eaten by diag = False
    if type == "full" and plotCI == "n" and addgrid_col is not None:
        canvas.rect(m1 - 0.5, n1 - 0.5, m2 + 0.5, n2 + 0.5, border=addgrid_col,
                    col=None)

    # R draws the cluster rectangles only for type = 'full'; for 'upper'
    # and 'lower' the port draws the outline of the shown cells instead
    if addrect is not None and order == "hclust":
        corrRect_hclust(corr, k=addrect, method=hclust_method, col=rect_col,
                        lwd=rect_lwd, canvas=canvas, type=type, diag=diag)

    corrPos = {
        "xName": [p[0] for p in PosName],
        "yName": [p[1] for p in PosName],
        "x": Pos[:, 0],
        "y": Pos[:, 1],
        "corr": DAT,
    }
    if pNew is not None:
        corrPos["p.value"] = pNew

    return CorrplotResult(corr=corr, rownames=rownames, colnames=colnames,
                          corrPos=corrPos, arg={"type": type},
                          fig=root_figure(fig), ax=ax,
                          canvas=canvas, order=ord_)


# ----------------------------------------------------------------------
# glyph geometry
# ----------------------------------------------------------------------
def _ellipse_vertices(dat, pos) -> np.ndarray:
    """Vertices for ``method='ellipse'``.

    R draws 99 points per ellipse from ``cos(k + acos(rho) / 2) / 2`` and
    ``cos(k - acos(rho) / 2) / 2``, then a NA row as a separator, scales by
    0.85 and shifts to the cell center.
    """
    k = np.linspace(0, 2 * np.pi, 99)
    out = []
    for rho, (px, py) in zip(dat, pos):
        rho = float(np.clip(rho, -1.0, 1.0))
        x = np.cos(k + np.arccos(rho) / 2) / 2
        y = np.cos(k - np.arccos(rho) / 2) / 2
        verts = np.column_stack([x, y]) * 0.85
        verts = verts + np.array([px, py])
        out.append(verts)
        out.append(np.array([[np.nan, np.nan]]))
    return np.vstack(out) if out else np.zeros((0, 2))


def _pie_vertices(dat, pos) -> np.ndarray:
    """Vertices for ``method='pie'``.

    The wedge starts at 12 o'clock and sweeps ``2 * pi * value``; the point
    count follows R's ``length = 0.5 * 100 * abs(theta) / pi``, rounded up.
    """
    out = []
    for value, (px, py) in zip(dat, pos):
        theta = float(value) * 2 * np.pi
        npts = int(np.ceil(0.5 * 100 * abs(theta) / np.pi))
        if npts > 0:
            k = np.linspace(np.pi / 2, np.pi / 2 - theta, npts)
            x = np.concatenate([[0], np.cos(k) / 2, [0]])
            y = np.concatenate([[0], np.sin(k) / 2, [0]])
        else:
            x = np.array([0.0, 0.0])
            y = np.array([0.0, 0.0])
        verts = np.column_stack([x, y]) * 0.85 + np.array([px, py])
        out.append(verts)
        out.append(np.array([[np.nan, np.nan]]))
    return np.vstack(out) if out else np.zeros((0, 2))


def _shade_segments(pos, dat, addshade: str) -> np.ndarray:
    """Hatch segments for ``method='shade'``.

    Positive cells get lines running lower-left to upper-right, negative cells
    the other way, matching R's ``shade.dat``.
    """
    rows = []
    for (x, y), rho in zip(pos, dat):
        x1, x2, y1, y2 = x - 0.5, x + 0.5, y - 0.5, y + 0.5
        if addshade in ("positive", "all") and rho > 0:
            rows.append([x1, y, x, y2])
            rows.append([x1, y1, x2, y2])
            rows.append([x, y1, x2, y])
        if addshade in ("negative", "all") and rho < 0:
            rows.append([x1, y, x, y1])
            rows.append([x1, y2, x2, y1])
            rows.append([x, y2, x2, y])
    return np.array(rows) if rows else np.zeros((0, 4))


def _margin_rect(mar, figsize, pointsize):
    """Convert R's ``mar`` (lines) into a matplotlib axes rectangle."""
    csi = _CSI_AT_PS12 * (pointsize / 12.0)
    bottom, left, top, right = [v * csi for v in mar]
    w, h = figsize
    x0 = left / w
    y0 = bottom / h
    width = max(1e-3, 1.0 - (left + right) / w)
    height = max(1e-3, 1.0 - (bottom + top) / h)
    return [x0, y0, width, height]
