"""The object ``corrplot()`` returns.

R returns an invisible list of ``corr``, ``corrPos`` and ``arg``. The Python
version returns the same three things plus the matplotlib figure and axes,
which R has no need for because it draws to the current device.
"""

from __future__ import annotations

import datetime
import os
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

__all__ = ["CorrplotResult"]


@dataclass
class CorrplotResult:
    """Result of :func:`corrplotpy.corrplot`.

    Attributes
    ----------
    corr : pandas.DataFrame
        The matrix as plotted, that is after any reordering.
    corrPos : pandas.DataFrame
        One row per drawn cell with ``xName``, ``yName``, ``x``, ``y``,
        ``corr`` and, when p-values were supplied, ``p.value``. From
        :func:`corrplotpy.corrplot` the rows are sorted by ``x`` ascending
        then ``y`` descending, as R sorts them; from
        :func:`corrplotpy.corrplot_mixed` the rows are sorted by ``xName``
        then ``yName``, as R's ``corrplot.mixed`` sorts them.
    arg : dict
        Arguments :func:`corrplotpy.corrRect` needs, currently ``type``.
    fig : matplotlib.figure.Figure
        The whole figure, also when ``ax`` is in a subfigure.
    ax : matplotlib.axes.Axes
    canvas : RCanvas
        The drawing surface, for text and symbols on top of the plot.
    order : numpy.ndarray
        Zero-based permutation applied to the input.
    """

    corr: Any
    corrPos: Any
    arg: dict
    fig: Any = None
    ax: Any = None
    canvas: Any = field(default=None, repr=False)
    rownames: Any = field(default=None, repr=False)
    colnames: Any = field(default=None, repr=False)
    order: Any = field(default=None, repr=False)

    def __post_init__(self):
        if isinstance(self.corr, np.ndarray):
            self.corr = pd.DataFrame(self.corr, index=self.rownames,
                                     columns=self.colnames)
        if isinstance(self.corrPos, dict):
            df = pd.DataFrame(self.corrPos)
            df = df.sort_values(["x", "y"], ascending=[True, False],
                                kind="stable").reset_index(drop=True)
            self.corrPos = df

    def savefig(self, path: str | os.PathLike[str], **kwargs):
        """Save the figure. ``dpi`` and other keywords go to matplotlib."""
        kwargs.setdefault("dpi", 100)
        self.fig.savefig(path, **kwargs)
        return path

    def close(self) -> None:
        """Close the matplotlib figure.

        ``corrplot()`` opens a figure for each call unless ``ax=`` is
        given, and matplotlib keeps all open figures in memory. Call
        ``close()`` after ``save()`` in a loop over many plots.
        """
        import matplotlib.pyplot as plt
        plt.close(self.fig)

    def save(self, path: str | os.PathLike[str], format: str | None = None, dpi: int = 200,
             size: tuple | None = None, transparent: bool = False,
             utc_name: bool = False, **kwargs) -> str:
        """Write the figure to a file.

        Parameters
        ----------
        path
            Output path, as a string or a ``pathlib.Path``. The extension
            sets the format when ``format`` is not given.
        format
            ``'png'``, ``'svg'``, ``'pdf'`` or any format matplotlib writes.
            The extension of ``path`` is replaced when it names another
            format. Any other text after a dot is part of the name, so
            ``save('alpha_0.05', format='png')`` writes ``alpha_0.05.png``.
        dpi
            Dots per inch. It changes the pixel count of a PNG. A vector
            format ignores it.
        size
            Figure size in inches as ``(width, height)``. The figure keeps
            its own size when this is not given.
        transparent
            True removes the figure and axes backgrounds, in any format that
            stores transparency. False keeps the figure's own background.
        utc_name
            True adds the UTC time to the file name, to the microsecond, in
            the form ``name_20260902T143005.123456Z.png``, and reserves the
            name by exclusive creation: if that name exists, or another
            process creates it first, a counter is added and the next name
            is tried, so the call does not write over an existing file. A
            reader can still see a partly written file while the write is
            in progress.
        **kwargs
            More keywords for matplotlib's ``savefig``.

        Returns
        -------
        str
            The path that was written.

        Notes
        -----
        ``size`` is applied for the write only; the figure returns to its
        previous size afterwards. ``transparent=True`` removes the figure
        and axes backgrounds in any format that stores transparency (PNG,
        SVG, PDF); ``False`` keeps the figure's own background, which is
        white unless it was changed.

        Examples
        --------
        >>> from corrplotpy import corrplot, mtcars
        >>> res = corrplot(mtcars().corr())
        >>> res.save('corr.png', dpi=300, transparent=True)  # doctest: +SKIP
        'corr.png'
        """
        from matplotlib.backend_bases import FigureCanvasBase

        path = os.fspath(path)
        stem, ext = os.path.splitext(path)
        suffix = ext.lstrip(".")
        if format is None:
            # the extension stays as typed: Linux file systems distinguish
            # corr.PNG from corr.png
            format = suffix.lower() or "png"
            suffix = suffix or format
        else:
            format = format.lstrip(".").lower()
            if suffix.lower() != format:
                # the formats of matplotlib, not those of the active backend:
                # the canvas of the pdf backend lists pdf only
                if suffix.lower() not in FigureCanvasBase.filetypes:
                    stem = path
                suffix = format
        old_size = tuple(self.fig.get_size_inches())
        if size is not None:
            self.fig.set_size_inches(*size)
        try:
            if utc_name:
                # exclusive creation reserves the name before the write, so
                # two writers cannot both take it
                stamp = datetime.datetime.now(datetime.timezone.utc).strftime(
                    "%Y%m%dT%H%M%S.%fZ")
                stem = "%s_%s" % (stem, stamp)
                out = "%s.%s" % (stem, suffix)
                counter = 1
                while True:
                    try:
                        fh = open(out, "xb")
                    except FileExistsError:
                        out = "%s_%d.%s" % (stem, counter, suffix)
                        counter += 1
                        continue
                    try:
                        with fh:
                            self.fig.savefig(fh, format=format, dpi=dpi,
                                             transparent=transparent, **kwargs)
                    except BaseException:
                        # the name was reserved before matplotlib checked the
                        # format; do not leave an empty file behind
                        try:
                            os.remove(out)
                        except OSError:
                            pass
                        raise
                    break
            else:
                out = "%s.%s" % (stem, suffix)
                self.fig.savefig(out, format=format, dpi=dpi,
                                 transparent=transparent, **kwargs)
        finally:
            if size is not None:
                self.fig.set_size_inches(*old_size)
        return out

    @property
    def size(self):
        """Figure size in inches as ``(width, height)``."""
        return tuple(self.fig.get_size_inches())

    def __getitem__(self, key):
        """Allow R-style access: ``res['corr']``, ``res['corrPos']``."""
        if key not in ("corr", "corrPos", "arg", "fig", "ax", "order"):
            raise KeyError(key)
        return getattr(self, key)
