"""Compare the values R and Python return, cell by cell.

For every example, both languages run the same call, capture the returned
``corrPos`` table, and the two tables are compared row by row: the variable
names in plot order, the cell coordinates, the values, and the p-values where
present. The result is written to ``docs/parity.md`` and printed.

Usage
-----
    python compare/compare_values.py [--outdir docs]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd
from run_all import PY_PREAMBLE, R_PREAMBLE

from examples import EXAMPLES

TOL = 1e-10


def _as_assignment(code: str, r: bool) -> str:
    """Turn a drawing call into one that keeps its return value."""
    lines = [ln for ln in code.strip().splitlines()]
    if any(ln.startswith("res") for ln in lines):
        return code
    if r:
        return "res <- " + code
    return "res = " + code


def run_r(tmpdir: str, gvals_path: str) -> None:
    lines = [R_PREAMBLE,
             "stopifnot(packageVersion('corrplot') == '0.95')",
             "write.csv(as.vector(t(G)), '%s', row.names = FALSE)" % gvals_path,
             "pdf(NULL)"]
    for ex in EXAMPLES:
        lines.append(_as_assignment(ex["r"], r=True))
        lines.append("write.csv(res$corrPos, '%s/%s_r.csv', row.names = FALSE)"
                     % (tmpdir, ex["id"]))
    lines.append("invisible(dev.off())")
    path = os.path.join(tmpdir, "values.R")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    subprocess.run(["Rscript", path], check=True, capture_output=True)


def run_py(tmpdir: str, gvals) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    env: dict = {"G_VALUES": gvals}
    exec(compile(PY_PREAMBLE, "<preamble>", "exec"), env)
    for ex in EXAMPLES:
        local_env = dict(env)
        exec(compile(_as_assignment(ex["py"], r=False), "<%s>" % ex["id"],
                     "exec"), local_env)
        res = local_env["res"]
        res.corrPos.to_csv("%s/%s_py.csv" % (tmpdir, ex["id"]), index=False)
        plt.close("all")


def compare(tmpdir: str) -> pd.DataFrame:
    rows = []
    for ex in EXAMPLES:
        r = pd.read_csv("%s/%s_r.csv" % (tmpdir, ex["id"]))
        p = pd.read_csv("%s/%s_py.csv" % (tmpdir, ex["id"]))
        row = {"example": ex["id"], "cells_R": len(r), "cells_Python": len(p)}

        if len(r) != len(p):
            row.update(names="different row count", max_abs_diff=np.nan,
                       coords="n/a", verdict="MISMATCH")
            rows.append(row)
            continue

        same_names = bool((r["xName"].astype(str).values
                           == p["xName"].astype(str).values).all()
                          and (r["yName"].astype(str).values
                               == p["yName"].astype(str).values).all())
        same_coords = bool(np.allclose(r[["x", "y"]].values,
                                       p[["x", "y"]].values, atol=TOL))
        diff = float(np.nanmax(np.abs(r["corr"].values - p["corr"].values)))
        if "p.value" in r.columns and "p.value" in p.columns:
            diff = max(diff, float(np.nanmax(np.abs(r["p.value"].values
                                                    - p["p.value"].values))))
        row.update(names="identical" if same_names else "reordered",
                   coords="identical" if same_coords else "differ",
                   max_abs_diff=diff,
                   verdict="MATCH" if (same_names and same_coords
                                       and diff < 1e-9) else "MISMATCH")
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="docs")
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        # forward slashes, because R reads a backslash in a string as an escape
        tmpdir = tmp.replace(os.sep, "/")
        gvals_path = tmpdir + "/g.csv"
        run_r(tmpdir, gvals_path)
        with open(gvals_path, encoding="utf-8") as fh:
            gvals = [float(v) for v in fh.readlines()[1:] if v.strip()]
        run_py(tmpdir, gvals)
        table = compare(tmpdir)

    os.makedirs(args.outdir, exist_ok=True)
    with open(os.path.join(args.outdir, "examples_parity.json"), "w",
              encoding="utf-8", newline="\n") as fh:
        json.dump({"compared": int(len(table)),
                   "matching": int((table.verdict == "MATCH").sum()),
                   "max_abs_diff": float(table["max_abs_diff"].max()),
                   "rows": table.to_dict(orient="records")},
                  fh, indent=1, default=str, allow_nan=False)
    out = os.path.join(args.outdir, "parity.md")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# Numeric parity with R corrplot 0.95\n\n")
        fh.write("Each row runs the same call in both languages and compares "
                 "the returned `corrPos` table: variable names in plot order, "
                 "cell coordinates, correlation values, and p-values where "
                 "present.\n\n")
        fh.write(table.to_markdown(index=False))
        fh.write("\n")
    print(table.to_string(index=False))
    print("\nwritten:", out)


if __name__ == "__main__":
    main()
