"""The color legend.

Port of ``R/colorlegend.R`` from corrplot 0.95. The legend is drawn in user
coordinates inside a box given by ``xlim`` and ``ylim``, which is how
``corrplot`` places it beside or below the matrix.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np

from ._rbase import RCanvas

__all__ = ["colorlegend"]


def colorlegend(colbar: Sequence[str], labels: Sequence, at=None,
                xlim=(0, 1), ylim=(0, 1), vertical: bool = True,
                ratio_colbar: float = 0.4, lim_segment="auto",
                align: str = "c", addlabels: bool = True,
                cex: float = 1.0, offset: float = 0.5,
                canvas: RCanvas | None = None, ax=None, col="black"):
    """Draw a color bar with tick marks and labels.

    R equivalent: ``colorlegend(colbar, labels, at, xlim, ylim, vertical,
    ratio.colbar, lim.segment, align, addlabels, ...)``.

    Parameters
    ----------
    colbar
        Colors, drawn from the bottom up when vertical, left to right
        otherwise.
    labels
        Tick labels.
    at
        Label positions in ``[0, 1]``. Defaults to evenly spaced.
    xlim, ylim
        Box the legend occupies, in user coordinates.
    vertical
        Vertical bar when true.
    ratio_colbar
        Bar thickness as a fraction of the box.
    lim_segment
        Tick length as ``(start, end)`` fractions, or ``'auto'``.
    align
        ``'l'``, ``'c'`` or ``'r'`` for label alignment (vertical bars only).
    addlabels
        Whether to draw the labels.
    cex
        Label size.
    offset
        Label offset in character widths, used for left and right alignment.
    canvas
        An :class:`~corrplotpy._rbase.RCanvas` to draw on.
    ax
        A matplotlib Axes, used when ``canvas`` is not given.
    col
        Label color.

    Returns
    -------
    RCanvas
        The canvas that was drawn on.
    """
    if canvas is None:
        if ax is None:
            raise ValueError("colorlegend needs canvas= or ax=")
        canvas = RCanvas(ax)

    colbar = list(colbar) if not isinstance(colbar, str) else [colbar]
    if not colbar:
        raise ValueError("colbar must contain at least one color")
    labels = list(labels)
    for lim_name, lim in (("xlim", xlim), ("ylim", ylim)):
        lim_values = np.asarray(lim, dtype=float).ravel()
        if lim_values.shape != (2,) or not np.all(np.isfinite(lim_values)):
            raise ValueError("%s must be two finite numbers; got %r"
                             % (lim_name, lim))
    if isinstance(ratio_colbar, bool) or not np.isfinite(ratio_colbar) \
            or not 0 < ratio_colbar <= 1:
        raise ValueError("ratio_colbar must be a number in (0, 1]; got %r"
                         % (ratio_colbar,))
    if at is None and addlabels:
        at = np.linspace(0.0, 1.0, len(labels))
    at = np.asarray(at, dtype=float).ravel() if at is not None else np.array([])
    if addlabels and len(at) != len(labels):
        raise ValueError("labels and at must have the same length; got %d "
                         "labels and %d positions" % (len(labels), len(at)))

    if isinstance(lim_segment, str) or lim_segment is None:
        lim_segment = (ratio_colbar, ratio_colbar * 1.2)

    if len(at) and (np.any(at < 0) or np.any(at > 1)):
        raise ValueError("at should be between 0 and 1")
    if len(lim_segment) != 2:
        raise ValueError("lim_segment should be a vector of length 2")
    if any(v < 0 or v > 1 for v in lim_segment):
        raise ValueError("lim_segment should be between 0 and 1")
    if align not in ("c", "l", "r"):
        raise ValueError("'align' should be one of 'c', 'l', 'r'")

    xgap = xlim[1] - xlim[0]
    ygap = ylim[1] - ylim[0]
    ln = len(colbar)
    rat1 = ratio_colbar
    rat2 = lim_segment

    if vertical:
        at_user = at * ygap + ylim[0]
        yyy = np.linspace(ylim[0], ylim[1], ln + 1)

        canvas.rect(np.repeat(xlim[0], ln), yyy[:ln],
                    np.repeat(xlim[0] + xgap * rat1, ln), yyy[1:],
                    col=list(colbar), border=list(colbar))
        canvas.rect(xlim[0], ylim[0], xlim[0] + xgap * rat1, ylim[1],
                    border="black", col=None)
        canvas.segments(xlim[0] + xgap * rat2[0], at_user,
                        xlim[0] + xgap * rat2[1], at_user, col="black")

        if addlabels:
            pos_xlabel = np.repeat(xlim[0] + xgap * max(max(rat2), rat1),
                                   len(at_user))
            if align == "l":
                canvas.text(pos_xlabel, at_user, labels, pos=4, offset=offset,
                            cex=cex, col=col)
            elif align == "r":
                canvas.text(np.repeat(xlim[1], len(at_user)), at_user, labels,
                            pos=2, offset=offset, cex=cex, col=col)
            else:
                canvas.text((pos_xlabel + xlim[1]) / 2, at_user, labels,
                            cex=cex, col=col)
    else:
        at_user = at * xgap + xlim[0]
        xxx = np.linspace(xlim[0], xlim[1], ln + 1)

        canvas.rect(xxx[:ln], np.repeat(ylim[1] - rat1 * ygap, ln),
                    xxx[1:], np.repeat(ylim[1], ln),
                    col=list(colbar), border=list(colbar))
        canvas.rect(xlim[0], ylim[1] - rat1 * ygap, xlim[1], ylim[1],
                    border="black", col=None)
        canvas.segments(at_user, ylim[1] - ygap * rat2[0],
                        at_user, ylim[1] - ygap * rat2[1], col="black")

        if addlabels:
            pos_ylabel = np.repeat(ylim[1] - ygap * max(max(rat2), rat1),
                                   len(at_user))
            canvas.text(at_user, pos_ylabel, labels, pos=1, offset=offset,
                        cex=cex, col=col)

    return canvas
