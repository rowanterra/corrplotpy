"""Draw a corrplot in a desktop window and compare the layout with Agg.

The test suite runs without a window. This script opens one with the backend
named on the command line, draws, saves, and closes the window. The label
margins depend on measured text widths, so the axis limits of the two
backends are compared within a tolerance: a window can have another
resolution, and hinted text widths change slightly with the resolution.

Usage
-----
    python compare/check_window.py --backend TkAgg
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from corrplotpy import corrplot, corrplot_mixed, mtcars

TOL = 0.02  # as a fraction of the axis range


def limits(ax) -> np.ndarray:
    return np.array([ax.get_xlim(), ax.get_ylim()])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--backend", required=True)
    args = ap.parse_args()
    m = mtcars().corr()

    plt.switch_backend("Agg")
    expected = limits(corrplot(m, order="hclust", addrect=3).ax)
    plt.close("all")

    plt.switch_backend(args.backend)
    res = corrplot(m, order="hclust", addrect=3)
    plt.show(block=False)
    plt.pause(0.5)
    difference = float(np.max(np.abs(limits(res.ax) - expected))
                       / np.ptp(expected[0]))
    print("%s, matplotlib %s, %s: largest limit difference %.2g of the axis range"
          % (sys.platform, matplotlib.__version__, matplotlib.get_backend(),
             difference))
    with tempfile.TemporaryDirectory() as tmp:
        out = res.save(os.path.join(tmp, "corr.png"))
        size = os.path.getsize(out)
    corrplot_mixed(m)
    plt.pause(0.5)
    plt.close("all")
    if size == 0 or difference > TOL:
        sys.exit("the window layout differs from the Agg layout")


if __name__ == "__main__":
    main()
