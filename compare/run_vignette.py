"""Render the vignette comparison in both languages and check the numbers.

Every chunk in ``compare/vignette.py`` is run twice, once by R corrplot 0.95
and once by corrplotpy, on identical canvases. Where a chunk ends in a plotting
call, the returned cell table is captured on both sides and compared.

Usage
-----
    python compare/run_vignette.py [--outdir docs/vig]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd
from vignette import all_chunks

from corrplotpy import __version__

DEFAULT_SIZE = (7.0, 7.0)

R_ENVIRONMENT = """
# Record the R session, so that a number in the documentation can be traced
# to the environment that produced it.
.si <- sessionInfo()
writeLines(jsonlite::toJSON(list(
  r_version = R.version.string, platform = .si$platform,
  locale = Sys.getlocale("LC_COLLATE"), blas = .si$BLAS, lapack = .si$LAPACK,
  corrplot = as.character(packageVersion("corrplot")),
  seriation = as.character(packageVersion("seriation")),
  recorded = format(Sys.time(), "%Y-%m-%dT%H:%M:%SZ", tz = "UTC")),
  auto_unbox = TRUE, pretty = TRUE), ENVFILE)
"""

R_PREAMBLE = """
suppressMessages(library(corrplot))
suppressMessages(library(seriation))
# The comparison is against corrplot 0.95. Stop if another version is loaded.
stopifnot(packageVersion("corrplot") == "0.95")

data(mtcars)
M <- cor(mtcars)
testRes <- cor.mtest(mtcars, conf.level = 0.95)

data(Zoo, package = 'seriation')
Z <- cor(Zoo[, -c(15, 17)])

set.seed(20)
N1 <- matrix(runif(80, 20, 26), 8)
N2 <- matrix(runif(80, -15, 10), 8)

dist2order <- function(corr, method, ...) {
  d_corr <- as.dist(1 - corr)
  s <- seriate(d_corr, method = method, ...)
  get_order(s)
}

write.csv(Z, file.path(SHARED, 'Z.csv'))
write.csv(N1, file.path(SHARED, 'N1.csv'), row.names = FALSE)
write.csv(N2, file.path(SHARED, 'N2.csv'), row.names = FALSE)
"""

PY_PREAMBLE = """
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import leaves_list, linkage, optimal_leaf_ordering
from scipy.spatial.distance import squareform

from corrplotpy import (corrplot, corrplot_mixed, cor_mtest, corrMatOrder,
                        corrRect, corrRect_hclust, colorlegend, COL1, COL2,
                        mtcars)
from corrplotpy._rbase import RCanvas

M = mtcars().corr()
testRes = cor_mtest(mtcars(), conf_level=0.95)

Z = pd.read_csv(SHARED + '/Z.csv', index_col=0)
N1 = pd.read_csv(SHARED + '/N1.csv').values
N2 = pd.read_csv(SHARED + '/N2.csv').values


def olo_order(corr):
    \"\"\"Optimal leaf ordering of the 1 - corr distance.\"\"\"
    d = squareform(1 - np.asarray(corr), checks=False)
    z = linkage(d, method='complete')
    return leaves_list(optimal_leaf_ordering(z, d))


def spectral_order(corr):
    \"\"\"Fiedler vector of the similarity graph Laplacian.\"\"\"
    w = np.asarray(corr, dtype=float).copy()
    np.fill_diagonal(w, 0.0)
    w = w - w.min()
    lap = np.diag(w.sum(axis=1)) - w
    _, vecs = np.linalg.eigh(lap)
    return np.argsort(vecs[:, 1])


def new_canvas(xlim, ylim, size=(8, 6)):
    \"\"\"A bare drawing surface, matching R's plot.new plus plot.window.\"\"\"
    fig = plt.figure(figsize=size)
    ax = fig.add_axes([0.014, 0.017, 0.972, 0.966])
    ax.set_axis_off()
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    return fig, ax
"""


def _last_call(code: str) -> str:
    """Name of the function the chunk's last statement calls, if any."""
    lines = [ln for ln in code.strip().splitlines()
             if ln.strip() and not ln.strip().startswith("#")]
    if not lines:
        return ""
    # walk back to the start of the last statement
    idx = len(lines) - 1
    while idx > 0 and re.match(r"^\s+\S", lines[idx]):
        idx -= 1
    m = re.match(r"\s*([A-Za-z_.][A-Za-z_.0-9]*)\(", lines[idx])
    return m.group(1) if m else ""


def wants_parity(chunk: dict) -> bool:
    """Whether both sides end in a call that returns a cell table."""
    if chunk.get("parity") is False:
        return False
    return (_last_call(chunk["r"]) in ("corrplot", "corrplot.mixed")
            and _last_call(chunk["py"]) in ("corrplot", "corrplot_mixed"))


def _assign_last(code: str, prefix: str) -> str:
    """Prefix the chunk's last statement with an assignment to ``res``."""
    lines = code.rstrip().splitlines()
    idx = len(lines) - 1
    while idx > 0 and (not lines[idx].strip()
                       or lines[idx].strip().startswith("#")
                       or re.match(r"^\s+\S", lines[idx])):
        idx -= 1
    lines[idx] = prefix + lines[idx].lstrip()
    return "\n".join(lines)


def write_r_script(path: str, outdir: str, shared: str) -> None:
    envfile = os.path.join(os.path.dirname(outdir), "r_environment.json")
    lines = ["SHARED <- '%s'" % shared, "ENVFILE <- '%s'" % envfile,
             R_PREAMBLE, R_ENVIRONMENT]
    for _, chunk in all_chunks():
        w, h = chunk.get("size", DEFAULT_SIZE)
        lines.append("png('%s/%s_r.png', width = %s, height = %s, units = 'in', "
                     "res = 100, pointsize = 12)" % (outdir, chunk["id"], w, h))
        lines.append("par(xpd = TRUE)")
        code = chunk["r"]
        if wants_parity(chunk):
            code = _assign_last(code, "res <- ")
        lines.append(code)
        if wants_parity(chunk):
            lines.append("write.csv(res$corrPos, '%s/%s_r.csv', row.names = FALSE)"
                         % (outdir, chunk["id"]))
        lines.append("invisible(dev.off())")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def run_python(outdir: str, shared: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    env: dict = {"SHARED": shared}
    exec(compile(PY_PREAMBLE, "<preamble>", "exec"), env)

    for _, chunk in all_chunks():
        code = chunk["py"]
        if wants_parity(chunk):
            code = _assign_last(code, "res = ")
        size = chunk.get("size", DEFAULT_SIZE)
        local_env = dict(env)
        local_env["_SIZE"] = size
        body = code.replace("corrplot(", "corrplot(", 1)
        plt.close("all")
        exec(compile(body, "<chunk %s>" % chunk["id"], "exec"), local_env)
        fig = plt.gcf()
        fig.set_size_inches(*size)
        fig.savefig("%s/%s_py.png" % (outdir, chunk["id"]), dpi=100)
        if wants_parity(chunk):
            local_env["res"].corrPos.to_csv(
                "%s/%s_py.csv" % (outdir, chunk["id"]), index=False)
        plt.close("all")


def compose(outdir: str) -> None:
    from PIL import Image, ImageDraw, ImageFont

    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 21)
    except OSError:
        font = ImageFont.load_default()  # type: ignore[assignment]

    for _, chunk in all_chunks():
        # corrplotpy on the left, R on the right, as everywhere in the docs
        left = Image.open("%s/%s_py.png" % (outdir, chunk["id"])).convert("RGB")
        right = Image.open("%s/%s_r.png" % (outdir, chunk["id"])).convert("RGB")
        h = max(left.height, right.height)
        band = 36
        canvas = Image.new("RGB", (left.width + right.width + 6, h + band), "white")
        canvas.paste(left, (0, band))
        canvas.paste(right, (left.width + 6, band))
        draw = ImageDraw.Draw(canvas)
        draw.text((10, 7), "Python corrplotpy %s" % __version__,
                  fill=(40, 40, 40), font=font)
        draw.text((left.width + 16, 7), "R corrplot 0.95", fill=(40, 40, 40),
                  font=font)
        draw.line([(left.width + 3, band), (left.width + 3, h + band)],
                  fill=(195, 195, 195), width=2)
        # quantize the shipped pair: these are flat-color plots, so 192
        # colors is lossless to the eye and roughly halves the repository
        canvas = canvas.convert("P", palette=Image.Palette.ADAPTIVE, colors=192)
        canvas.save("%s/%s.png" % (outdir, chunk["id"]), optimize=True)


def compare_values(outdir: str) -> pd.DataFrame:
    rows = []
    for section, chunk in all_chunks():
        if not wants_parity(chunk):
            rows.append({"chunk": chunk["id"], "section": section["id"],
                         "cells": None, "verdict": "figure only"})
            continue
        r = pd.read_csv("%s/%s_r.csv" % (outdir, chunk["id"]))
        p = pd.read_csv("%s/%s_py.csv" % (outdir, chunk["id"]))
        if len(r) != len(p):
            rows.append({"chunk": chunk["id"], "section": section["id"],
                         "cells": len(r), "max_abs_diff": np.nan,
                         "verdict": "MISMATCH (row count)"})
            continue
        same_names = bool(
            (r["xName"].astype(str).values == p["xName"].astype(str).values).all()
            and (r["yName"].astype(str).values == p["yName"].astype(str).values).all())
        same_coords = bool(np.allclose(r[["x", "y"]].values, p[["x", "y"]].values))
        diff = float(np.nanmax(np.abs(r["corr"].values - p["corr"].values)))
        if "p.value" in r.columns and "p.value" in p.columns:
            diff = max(diff, float(np.nanmax(np.abs(r["p.value"].values
                                                    - p["p.value"].values))))
        rows.append({"chunk": chunk["id"], "section": section["id"],
                     "cells": len(r), "max_abs_diff": diff,
                     "verdict": "MATCH" if (same_names and same_coords
                                            and diff < 1e-9) else "MISMATCH"})
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="docs/vig")
    args = ap.parse_args()
    # R reads a backslash in a string as an escape, so the paths that go into
    # the R script have forward slashes on Windows as well
    outdir = os.path.abspath(args.outdir).replace(os.sep, "/")
    shared = outdir + "/shared"
    os.makedirs(shared, exist_ok=True)

    script = os.path.join(outdir, "_vignette.R")
    write_r_script(script, outdir, shared)
    subprocess.run(["Rscript", script], check=True)

    run_python(outdir, shared)
    compose(outdir)

    table = compare_values(outdir)
    print(table.to_string(index=False))
    checked = table[table.verdict != "figure only"]
    print("\nchunks with a comparable cell table: %d, matching: %d"
          % (len(checked), (checked.verdict == "MATCH").sum()))

    # the machine-readable summary the documentation reads
    summary_path = os.path.join(os.path.dirname(outdir), "vignette_parity.json")
    with open(summary_path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({
            "figures": int(len(table)),
            "compared": int(len(checked)),
            "matching": int((checked.verdict == "MATCH").sum()),
            "max_abs_diff": float(checked["max_abs_diff"].max()),
            "not_compared": [str(c) for c in table[table.verdict == "figure only"]["chunk"]],
            "rows": [{k: (None if isinstance(v, float) and not math.isfinite(v)
                          else v) for k, v in row.items()}
                     for row in table.to_dict(orient="records")],
        }, fh, indent=1, default=str, allow_nan=False)
    print("written:", summary_path)


if __name__ == "__main__":
    main()
