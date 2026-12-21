"""Write the data that the style builder in the document uses.

The builder in the "How to use" tab draws a preview in the browser. The
preview must agree with corrplotpy, so every number it uses comes from
corrplotpy itself: the correlation matrix, the p-values, the four sequences,
the cluster sizes, and the palettes.

Usage
-----
    python compare/make_builder_data.py [--out docs/builder_data.json]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import warnings

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np

from corrplotpy import COL1, COL2, cor_mtest, corrMatOrder, mtcars
from corrplotpy.colors import DIVERGING_PALETTES, SEQUENTIAL_PALETTES
from corrplotpy.core import _as_color_list
from corrplotpy.order import cutree_order

# mtcars has ties, so R and corrplotpy warn for the exact rank tests; the
# warning is expected here and would only clutter the build log
warnings.filterwarnings("ignore", message="Cannot compute exact p-value")

COR_METHODS = ("pearson", "spearman", "kendall")


def one_method(data, method: str) -> dict:
    """The matrix, the p-values, the sequences and the cluster sizes.

    Each coefficient gives a different matrix, so it also gives different
    sequences and different clusters. The preview needs all of them.
    """
    M = data.corr(method=method)
    values = np.asarray(M.values, dtype=float)
    tests = cor_mtest(data, method=method, conf_level=0.95)

    orders = {"original": list(range(M.shape[0]))}
    for name in ("AOE", "FPC", "hclust", "alphabet"):
        orders[name] = [int(i) for i in corrMatOrder(M, order=name)]

    rects = {}
    for k in range(2, 7):
        _, sizes = cutree_order(values, k=k, method="complete")
        rects[str(k)] = [int(s) for s in sizes]

    return {
        "corr": [[round(float(v), 12) for v in row] for row in values],
        "p": [[round(float(v), 12) for v in row]
              for row in np.asarray(tests["p"].values, dtype=float)],
        "orders": orders,
        "rects": rects,
    }


def build() -> dict:
    data = mtcars()
    names = [str(c) for c in data.corr().columns]

    palettes = {}
    for name in DIVERGING_PALETTES:
        palettes["COL2:" + name] = COL2(name, 200)
    for name in SEQUENTIAL_PALETTES:
        palettes["COL1:" + name] = COL1(name, 200)
    # matplotlib colormaps, sampled the way corrplot(col=name) samples them
    for name in ("viridis", "cividis", "plasma", "magma"):
        palettes["mpl:" + name] = _as_color_list(name)

    return {
        "source": "corrplotpy, from R's mtcars",
        "names": names,
        "methods": {m: one_method(data, m) for m in COR_METHODS},
        "palettes": palettes,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/builder_data.json")
    args = ap.parse_args()
    payload = build()
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, separators=(",", ":"))
    print("written: %s (%d coefficients, %d palettes, %d variables)"
          % (args.out, len(payload["methods"]), len(payload["palettes"]),
             len(payload["names"])))


if __name__ == "__main__":
    main()
