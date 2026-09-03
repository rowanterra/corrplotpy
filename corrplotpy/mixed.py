"""Two methods in one plot.

Port of ``R/corrplot.mixed.R`` from corrplot 0.95: an upper triangle drawn
with one method, a lower triangle drawn with another, on shared axes.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np
import pandas as pd

from .core import corrplot
from .rect import corrRect_hclust
from .result import CorrplotResult

__all__ = ["corrplot_mixed"]


def _adjust_plotCI(plotCI: str, method: str) -> str:
    """``plotCI='rect'`` only works with circle and square glyphs."""
    if plotCI != "rect" or method in ("circle", "square"):
        return plotCI
    return "n"


def corrplot_mixed(corr, lower: str = "number", upper: str = "circle",
                   tl_pos: str = "d", diag: str = "n", bg: str = "white",
                   addgrid_col: str = "grey", lower_col=None, upper_col=None,
                   plotCI: str = "n", mar: Sequence[float] = (0, 0, 0, 0),
                   ax=None, figsize=(7.0, 7.0), pointsize: float = 12.0,
                   **kwargs) -> CorrplotResult:
    """Draw the upper and lower triangles with different methods.

    R equivalent: ``corrplot.mixed(corr, lower, upper, tl.pos, diag, bg,
    addgrid.col, lower.col, upper.col, plotCI, mar, ...)``.

    Parameters
    ----------
    corr
        Correlation matrix.
    lower, upper
        Method for each triangle, from :data:`corrplotpy.core.METHODS`.
    tl_pos
        ``'d'`` (labels on the diagonal), ``'lt'`` or ``'n'``.
    diag
        Which triangle owns the diagonal: ``'n'`` for neither, ``'l'`` for
        lower, ``'u'`` for upper.
    bg, addgrid_col
        Cell background and grid color, applied to both triangles.
    lower_col, upper_col
        Separate palettes per triangle.
    plotCI
        Confidence interval display, adjusted per triangle when a method
        cannot draw it.
    mar
        Margins in lines of text.
    ax, figsize, pointsize
        Matplotlib settings, as in :func:`corrplotpy.corrplot`.
    **kwargs
        Passed to both ``corrplot`` calls. ``addrect`` (with
        ``order='hclust'``), ``rect_col`` and ``rect_lwd`` outline each
        cluster once with the rectangle over the whole block; R draws no
        cluster rectangles in a mixed plot.

    Returns
    -------
    CorrplotResult
        With ``corrPos`` holding the cells of both triangles, sorted by
        ``xName`` then ``yName`` as R's ``corrplot.mixed`` sorts them.

    Examples
    --------
    >>> from corrplotpy import corrplot_mixed, mtcars
    >>> res = corrplot_mixed(mtcars().corr(), lower="ellipse", upper="number")
    """
    if tl_pos not in ("d", "lt", "n"):
        raise ValueError("'tl_pos' should be one of 'd', 'lt', 'n'")
    if diag not in ("n", "l", "u"):
        raise ValueError("'diag' should be one of 'n', 'l', 'u'")

    plotCI_lower = _adjust_plotCI(plotCI, lower)
    plotCI_upper = _adjust_plotCI(plotCI, upper)

    # Both triangles are shown, so a cluster is outlined once, with the
    # rectangle over the whole block, after the two triangles are drawn.
    # R passes addrect to both calls, which draw nothing for a triangle.
    addrect = kwargs.pop("addrect", None)
    rect_col = kwargs.pop("rect_col", "black")
    rect_lwd = kwargs.pop("rect_lwd", 2)

    res1 = corrplot(corr, type="upper", method=upper, diag=True,
                    tl_pos=tl_pos, plotCI=plotCI_upper, bg=bg,
                    addgrid_col=addgrid_col, col=upper_col, mar=mar,
                    ax=ax, figsize=figsize, pointsize=pointsize, **kwargs)

    res2 = corrplot(corr, add=True, type="lower", method=lower,
                    diag=(diag == "l"), bg=bg, addgrid_col=addgrid_col,
                    tl_pos="n", cl_pos="n", plotCI=plotCI_lower,
                    col=lower_col, mar=mar, ax=res1.ax,
                    pointsize=pointsize, **kwargs)

    n = res1.corr.shape[0]
    if addrect is not None and kwargs.get("order") == "hclust":
        corrRect_hclust(res1.corr, k=addrect,
                        method=kwargs.get("hclust_method", "complete"),
                        col=rect_col, lwd=rect_lwd, canvas=res1.canvas)
    if diag == "n" and tl_pos != "d":
        res1.canvas.symbols_squares(
            np.column_stack([np.arange(1, n + 1), np.arange(n, 0, -1)]),
            np.ones(n), fg=addgrid_col, bg=bg)

    corrPos = pd.concat([res1.corrPos, res2.corrPos], ignore_index=True)
    corrPos = corrPos.sort_values(["xName", "yName"], kind="stable").reset_index(drop=True)

    return CorrplotResult(corr=res1.corr, corrPos=corrPos, arg=res1.arg,
                          fig=res1.fig, ax=res1.ax, canvas=res1.canvas,
                          order=res1.order)
