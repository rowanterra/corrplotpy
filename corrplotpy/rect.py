"""Rectangles drawn over a plotted matrix.

Port of ``R/corrRect.R`` and ``R/corrRect.hclust.R`` from corrplot 0.95.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np

from ._rbase import RCanvas
from .order import cutree_order

__all__ = ["corrRect", "corrRect_hclust", "cluster_outline"]


def _resolve_canvas(canvas, ax):
    if canvas is not None:
        return canvas
    if ax is not None:
        return RCanvas(ax)
    raise ValueError("pass canvas=, ax=, or a corrplot result")


def cluster_outline(start: int, stop: int, n: int, type: str = "full",
                    diag: bool = True) -> np.ndarray:
    """Vertices of the outline of one cluster block, in plot coordinates.

    The block contains the variables ``start`` to ``stop - 1`` (zero-based) of
    an ``n`` by ``n`` matrix plotted with :func:`corrplotpy.corrplot`. For
    ``type='full'`` the outline is the rectangle that R draws. For
    ``type='upper'`` and ``type='lower'`` the outline follows the cells that
    are shown, so the block is drawn as a stepped triangle; ``diag`` says
    whether the diagonal cells are shown. R has no equivalent, because
    ``corrplot`` in R draws cluster rectangles only for ``type='full'``.

    Returns
    -------
    numpy.ndarray
        ``(m, 2)`` array of vertices, or an empty array when the block has
        no shown cell.
    """
    if type not in ("full", "upper", "lower"):
        raise ValueError("type must be 'full', 'upper' or 'lower'; got %r"
                         % (type,))
    p, q = int(start), int(stop)
    # cell (i, j), one-based, is drawn at x = j, y = n - i + 1
    if type == "full":
        return np.array([[p + 0.5, n - p + 0.5], [q + 0.5, n - p + 0.5],
                         [q + 0.5, n - q + 0.5], [p + 0.5, n - q + 0.5]])
    d = 0 if diag else 1
    if q - p <= d:
        return np.empty((0, 2))
    pts: list[list[float]] = []
    if type == "upper":
        # top edge, right edge, then the steps back along the diagonal
        pts.append([p + d + 0.5, n - p + 0.5])
        pts.append([q + 0.5, n - p + 0.5])
        pts.append([q + 0.5, n - q + d + 0.5])
        for t in range(q, p + d, -1):
            pts.append([t - 0.5, n - t + d + 0.5])
            pts.append([t - 0.5, n - t + d + 1.5])
    else:
        # left edge, bottom edge, then the steps back along the diagonal
        pts.append([p + 0.5, n - p - d + 0.5])
        pts.append([p + 0.5, n - q + 0.5])
        pts.append([q - d + 0.5, n - q + 0.5])
        for t in range(q, p + d, -1):
            pts.append([t - d + 0.5, n - t + 1.5])
            pts.append([t - d - 0.5, n - t + 1.5])
    # the last step lands on the first vertex; drop the repeat
    return np.array(pts[:-1])


def corrRect_hclust(corr, k: int = 2, col: str = "black", lwd: float = 2,
                    method: str = "complete", canvas: RCanvas | None = None,
                    ax=None, type: str = "full", diag: bool = True):
    """Draw outlines around ``k`` clusters of a plotted matrix.

    R equivalent: ``corrRect.hclust(corr, k, col, lwd, method)``. The
    ``type`` and ``diag`` arguments are additions: for ``type='upper'`` or
    ``type='lower'`` the outline follows the cells that are shown (see
    :func:`cluster_outline`), where R would draw the full rectangle.

    Parameters
    ----------
    corr
        The matrix as plotted, already in dendrogram order.
    k
        Number of clusters.
    col, lwd
        Rectangle color and line width.
    method
        Linkage, one of :data:`corrplotpy.order.HCLUST_METHODS`.
    canvas, ax
        Where to draw.
    type, diag
        The ``type`` and ``diag`` the matrix was plotted with. With
        ``'upper'`` or ``'lower'`` each outline is a stepped triangle over
        the shown cells.

    Returns
    -------
    numpy.ndarray
        Cluster sizes, in the order the outlines were drawn.
    """
    canvas = _resolve_canvas(canvas, ax)
    values = np.asarray(getattr(corr, "values", corr), dtype=float)
    if values.ndim != 2 or values.shape[0] != values.shape[1]:
        raise ValueError("corr must be a square matrix; got shape %s"
                         % (values.shape,))
    n = values.shape[0]
    if not float(k).is_integer() or not 1 <= int(k) <= n:
        raise ValueError("k must be a whole number between 1 and the number "
                         "of variables, %d; got %r" % (n, k))
    k = int(k)
    _, clustab = cutree_order(values, k=k, method=method)
    if len(clustab) != k or np.any(clustab <= 0) or clustab.sum() != n:
        raise RuntimeError("cutree_order returned %d clusters with sizes %s "
                           "for k = %d and n = %d" % (len(clustab),
                                                       clustab.tolist(), k, n))
    cu = np.concatenate([[0], np.cumsum(clustab)])

    if type == "full":
        canvas.rect(cu[:k] + 0.5, n - cu[:k] + 0.5, cu[1:] + 0.5,
                    n - cu[1:] + 0.5, border=col, col=None, lwd=lwd)
    else:
        for start, stop in zip(cu[:k], cu[1:]):
            xy = cluster_outline(int(start), int(stop), n, type, diag)
            if len(xy):
                canvas.polygon(xy, border=col, col=None, lwd=lwd)
    return clustab


def corrRect(corrRes=None, index: Sequence[int] | None = None,
             name: Sequence[str] | None = None, namesMat=None,
             col: str = "black", lwd: float = 2, canvas: RCanvas | None = None,
             ax=None):
    """Draw rectangles on a plotted matrix, by position, by name, or by corner.

    R equivalent: ``corrRect(corrRes, index, name, namesMat, col, lwd, ...)``.
    Exactly one of ``index``, ``name`` and ``namesMat`` may be given.

    Parameters
    ----------
    corrRes
        The result of :func:`corrplotpy.corrplot`.
    index
        One-based cut points, as in R: ``[1, 3, 6]`` draws blocks 1 to 2 and
        3 to 5 along the diagonal.
    name
        Variable names used as cut points, translated to positions.
    namesMat
        Rows of ``(xName1, yName1, xName2, yName2)`` naming two opposite
        corners of each rectangle.
    col, lwd
        Rectangle color and line width.
    canvas, ax
        Where to draw. Taken from ``corrRes`` when omitted.

    Returns
    -------
    The ``corrRes`` that was passed in, so calls can be chained.
    """
    if corrRes is None or not hasattr(corrRes, "corr"):
        raise ValueError("corrRes is required and must be the result of corrplot()")
    given = sum(x is not None for x in (index, name, namesMat))
    if given != 1:
        raise ValueError("give exactly one of index, name or namesMat")

    if canvas is None and ax is None:
        canvas = getattr(corrRes, "canvas", None)
    canvas = _resolve_canvas(canvas, ax)

    corr = corrRes.corr
    corrPos = corrRes.corrPos
    type_ = corrRes.arg["type"]

    cName = [str(c) for c in corr.columns]
    rName = [str(r) for r in corr.index]
    nrow = corr.shape[0]

    if name is not None:
        if cName != rName:
            raise ValueError(
                "row names and column names must be the same to use index or name")
        if not all(nm in cName for nm in name):
            raise ValueError("Non-existent name found!")
        index = [cName.index(nm) + 1 for nm in name]

    if index is not None:
        if cName != rName:
            raise ValueError(
                "row names and column names must be the same to use index or name")
        idx = np.atleast_1d(np.asarray(index, dtype=float))
        if idx.ndim != 1 or len(idx) < 2:
            raise ValueError("index must list at least two cut points, as in "
                             "[1, 3, 6]; got %r" % (index,))
        if (not np.all(np.isfinite(idx)) or np.any(idx != np.floor(idx))
                or idx[0] < 1 or idx[-1] > nrow or np.any(np.diff(idx) <= 0)):
            raise ValueError("index must be increasing whole numbers from 1 "
                             "to %d; got %r" % (nrow, index))
        n_idx = len(idx)
        idx[:n_idx - 1] = idx[:n_idx - 1] - 1

        x1 = idx[:n_idx - 1] + 0.5
        y1 = nrow - idx[:n_idx - 1] + 0.5
        x2 = idx[1:] + 0.5
        y2 = nrow - idx[1:] + 0.5

        S = np.column_stack([
            np.concatenate([x1, x1, x2, x2]),
            np.concatenate([y1, y1, y2, y2]),
            np.concatenate([x2, x1, x2, x1]),
            np.concatenate([y1, y2, y1, y2]),
        ])
        St = S.copy()
        St[:, 1] = np.abs(St[:, 1] - nrow - 1)
        St[:, 3] = np.abs(St[:, 3] - nrow - 1)

        if type_ == "upper":
            keep = ((St[:, 0] - St[:, 1]) > -0.1) & ((St[:, 2] - St[:, 3]) > -0.1)
            S = S[keep]
        elif type_ == "lower":
            keep = ((St[:, 1] - St[:, 0]) > -0.1) & ((St[:, 3] - St[:, 2]) > -0.1)
            S = S[keep]

        canvas.segments(S[:, 0], S[:, 1], S[:, 2], S[:, 3], col=col, lwd=lwd)

    if namesMat is not None:
        nm = np.asarray(namesMat, dtype=object)
        if nm.ndim == 1 and nm.size % 4 == 0 and nm.size:
            nm = nm.reshape(-1, 4)
        if nm.ndim != 2 or nm.shape[1] != 4 or nm.shape[0] == 0:
            raise ValueError("namesMat must contain rows of four names, "
                             "(xName1, yName1, xName2, yName2); got shape %s"
                             % (nm.shape,))
        xy1 = _get_char_xy(nm[:, 0:2], corrPos)
        xy2 = _get_char_xy(nm[:, 2:4], corrPos)
        xy = np.hstack([xy1, xy2])

        x1 = xy[:, [0, 2]].min(axis=1) - 0.5
        y1 = xy[:, [1, 3]].min(axis=1) - 0.5
        x2 = xy[:, [0, 2]].max(axis=1) + 0.5
        y2 = xy[:, [1, 3]].max(axis=1) + 0.5
        canvas.rect(x1, y1, x2, y2, border=col, col=None, lwd=lwd)

    return corrRes


def _get_char_xy(pairs, corrPos) -> np.ndarray:
    """Look up plotted coordinates for (xName, yName) pairs."""
    out = []
    for xn, yn in pairs:
        hit = corrPos[(corrPos["xName"] == xn) & (corrPos["yName"] == yn)]
        if len(hit) == 0:
            raise ValueError("%s, %s paired X-Y names were not found!" % (xn, yn))
        out.append([float(hit["x"].iloc[0]), float(hit["y"].iloc[0])])
    return np.array(out, dtype=float)
