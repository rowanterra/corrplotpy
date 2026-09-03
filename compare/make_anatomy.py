"""Draw the anatomy of a corrplot: every part, numbered, with its parameter.

One plot uses most of the features at once. Numbered markers sit on the
parts, and a key beside the plot gives the name of each part and the
parameter that changes it. Markers and a key avoid leader lines, which cross
each other on a plot this dense.

Usage
-----
    python compare/make_anatomy.py [--out docs/anatomy.png]
"""

from __future__ import annotations

import argparse
import os
import sys

import matplotlib

matplotlib.use("Agg")

import matplotlib.patches
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from corrplotpy import __version__, cor_mtest, corrplot, mtcars
from corrplotpy._rbase import resolve_font

INK = "#1e2420"
PLUM = "#6a4a74"
FOREST = "#24503d"

# The parts: a short name, the label in the key, the parameter. The
# numbers are assigned in build() from the position of each marker, so the
# numbering reads left to right along the top, then the left side, then
# left to right along the bottom.
PARTS = {
    "cell": ("cell, one pair of variables", ""),
    "size": ("symbol, sized by |r|", "method="),
    "color": ("symbol color, from the palette", "col="),
    "number": ("correlation printed in the cell", "addCoef_col=, number_cex="),
    "blank": ("blank cell: p above the level", "p_mat=, sig_level=, insig="),
    "rect": ("rectangle around a cluster", "order='hclust', addrect="),
    "legend": ("color legend", "cl_pos=, cl_ratio="),
    "colnames": ("column names", "tl_col=, tl_srt="),
    "rownames": ("row names", "tl_srt_row=  (Python only)"),
    "diag": ("diagonal", "diag="),
    "grid": ("grid", "addgrid_col="),
}

# corrplot draws with rising zorders; the markers must sit above all of it
Z = 10000


def marker(ax, n: int, at, target) -> None:
    """A numbered disc outside the matrix, with an arrow to the part.

    ``at`` is where the disc goes and ``target`` is the point the arrow
    reaches, both in data coordinates. The disc is a scatter marker, which
    is a true circle in display space whatever the digits inside it.
    """
    ax.annotate("", xy=target, xytext=at, zorder=Z - 1, annotation_clip=False,
                arrowprops=dict(arrowstyle="-|>", color=PLUM, lw=1.1,
                                shrinkA=9, shrinkB=2, mutation_scale=9))
    ax.scatter([at[0]], [at[1]], s=300, c=PLUM, linewidths=0, zorder=Z,
               clip_on=False)
    ax.text(at[0], at[1], str(n), color="white", fontsize=8.5,
            fontweight="bold", ha="center", va="center", zorder=Z + 1,
            clip_on=False, fontfamily=resolve_font(None, warn=False))


def build(out: str) -> str:
    from corrplotpy.order import cutree_order

    data = mtcars()
    M = data.corr()
    tests = cor_mtest(data, conf_level=0.95)

    fig = plt.figure(figsize=(12.4, 7.6), dpi=150)
    ax = fig.add_axes((0.02, 0.06, 0.60, 0.90))

    res = corrplot(M, order="hclust", addrect=2, p_mat=tests["p"],
                   sig_level=0.05, insig="blank",
                   addCoef_col="auto", number_cex=0.55,
                   tl_col=INK, tl_srt=45, tl_srt_row=0, ax=ax)

    pos = res.corrPos
    n = len(res.corr)

    # Targets come from the bottom row, so every arrow is short and enters
    # from below, where nothing else is drawn.
    bottom = pos[pos["y"] == 1].copy()

    # The cells that the bottom markers point at, chosen so that the parts
    # read from the simple ones to the extras and the markers run left to
    # right along the bottom, then up the left side, then along the top.
    def cell(name):
        hit = bottom[bottom["xName"] == name]
        assert len(hit) == 1, name
        return hit.iloc[0]

    plain = cell("wt")       # 1: a cell with a significant correlation
    red = cell("disp")       # 2: a red symbol
    blank = cell("vs")       # 3: a cell left blank by the test
    mid = cell("drat")       # 4: a printed correlation
    big = cell("am")         # 5: a large symbol
    diag = cell("gear")      # 6: the diagonal
    assert plain["p.value"] <= 0.05 and red["corr"] < 0 and big["corr"] > 0.7
    assert blank["p.value"] > 0.05
    assert plain["x"] < red["x"] < blank["x"] < mid["x"] < big["x"] < diag["x"]

    below = -0.95
    _, sizes = cutree_order(np.asarray(M.values, dtype=float), k=2,
                            method="complete")
    k1 = int(sizes[0])
    blocks = [pt for pt in ax.patches
              if isinstance(pt, matplotlib.patches.Rectangle)
              and pt.get_x() > n + 0.5]
    lx = min(pt.get_x() for pt in blocks)
    rx = max(pt.get_x() + pt.get_width() for pt in blocks)
    ty = max(pt.get_y() + pt.get_height() for pt in blocks)
    x0 = ax.get_xlim()[0]
    row_y = float(pos[pos["yName"] == "drat"]["y"].iloc[0])

    # (part, disc position, arrow target), in the order of the key
    markers = [
        ("cell", (plain["x"], below), (plain["x"], plain["y"] - 0.3)),
        ("color", (red["x"], below), (red["x"], red["y"] - 0.3)),
        ("blank", (blank["x"], below), (blank["x"], blank["y"] - 0.2)),
        ("number", (mid["x"], below), (mid["x"], mid["y"] - 0.12)),
        ("size", (big["x"], below), (big["x"], big["y"] - 0.3)),
        ("diag", (diag["x"], below), (diag["x"], diag["y"] - 0.3)),
        ("grid", (n + 1.55, below), (n + 0.5, 0.75)),
        ("rownames", (x0 - 0.15, row_y + 1.4), (x0 + 0.45, row_y + 0.3)),
        ("colnames", (x0 - 0.15, n + 1.9), (0.85, n + 1.0)),
        ("rect", (k1 + 1.7, n + 1.9), (k1 + 0.5, n + 0.5)),
        ("legend", ((lx + rx) / 2.0, ty + 1.3), ((lx + rx) / 2.0, ty)),
    ]
    key = []
    for num, (part, at, target) in enumerate(markers, start=1):
        marker(ax, num, at, target)
        key.append((num,) + PARTS[part])

    # the key, in figure coordinates
    fam = resolve_font(None, warn=False)
    fig.text(0.655, 0.93, "Anatomy of a corrplot in corrplotpy", color=FOREST,
             fontsize=13, fontweight="bold", va="top", fontfamily=fam)
    fig.text(0.655, 0.895, "corrplotpy %s" % __version__, color="#6c7069",
             fontsize=9.5, va="top", fontfamily=fam)
    y = 0.835
    for num, part, param in key:
        # a scatter marker, sized in points, stays round whatever the
        # figure proportions; a Circle in figure fractions does not
        ax.scatter([0.668], [y], s=300, c=PLUM, linewidths=0,
                   transform=fig.transFigure, clip_on=False, zorder=Z)
        fig.text(0.668, y, str(num), color="white", fontsize=9, ha="center",
                 va="center", fontweight="bold", fontfamily=fam)
        fig.text(0.695, y + 0.004, part, color=INK, fontsize=10.5,
                 va="center", fontfamily=fam)
        if param:
            fig.text(0.695, y - 0.024, param, color=PLUM, fontsize=9.2,
                     va="center", fontfamily="monospace")
        y -= 0.072

    fig.savefig(out, dpi=150, facecolor="white")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/anatomy.png")
    args = ap.parse_args()
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    print("written:", build(os.path.abspath(args.out)))


if __name__ == "__main__":
    main()
