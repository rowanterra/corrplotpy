"""Compare cor_test with R's cor.test over a grid of cases.

The grid covers sample size, method, alternative, the exact switch, ties,
and the continuity correction. Python makes the data with a fixed seed and
writes it to a CSV file; R reads the file, runs ``cor.test`` on each case,
and writes its estimate, statistic and p-value; Python then compares. The
summary goes to ``docs/tests_parity.json``, and the documentation reads its
numbers from that file rather than from a typed-in figure.

The R session is recorded: R version, package versions, platform and
locale, so that a number in the documentation can be traced to the
environment that produced it.

Usage
-----
    python compare/compare_tests.py [--out docs/tests_parity.json]
"""

from __future__ import annotations

import argparse
import datetime
import itertools
import json
import os
import subprocess
import sys
import tempfile
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from corrplotpy import __version__
from corrplotpy.mtest import cor_test

SIZES = (5, 7, 9, 10, 15, 25, 40, 60, 100)
METHODS = ("pearson", "kendall", "spearman")
ALTERNATIVES = ("two.sided", "less", "greater")
EXACT = (None, True, False)
TIES = (False, True)

R_SCRIPT = r"""
suppressMessages(library(jsonlite))
cases <- read.csv(commandArgs(TRUE)[1], stringsAsFactors = FALSE)
data <- read.csv(commandArgs(TRUE)[2], stringsAsFactors = FALSE)
out <- vector("list", nrow(cases))
for (i in seq_len(nrow(cases))) {
  cs <- cases[i, ]
  d <- data[data$case == cs$case, ]
  ex <- if (is.na(cs$exact)) NULL else as.logical(cs$exact)
  r <- suppressWarnings(cor.test(d$x, d$y, method = cs$method,
                                 alternative = cs$alternative,
                                 exact = ex, continuity = cs$continuity))
  out[[i]] <- list(case = cs$case, estimate = unname(r$estimate),
                   statistic = unname(r$statistic), p = r$p.value)
}
si <- sessionInfo()
env <- list(r_version = R.version.string, platform = si$platform,
            locale = Sys.getlocale("LC_COLLATE"),
            blas = si$BLAS, lapack = si$LAPACK,
            corrplot = as.character(packageVersion("corrplot")))
cat(toJSON(list(results = out, env = env), auto_unbox = TRUE, digits = NA))
"""


def make_data(rng: np.random.Generator, n: int, ties: bool):
    """One pair of samples. With ties, values are rounded to a coarse grid
    so that both vectors repeat values."""
    x = rng.normal(size=n)
    y = 0.6 * x + rng.normal(size=n)
    if ties:
        x = np.round(x * 2) / 2
        y = np.round(y * 2) / 2
    return x, y


def build_cases():
    rng = np.random.default_rng(20260902)
    cases, rows = [], []
    k = 0
    grid = list(itertools.product(SIZES, METHODS, ALTERNATIVES, EXACT, TIES))
    grid += [(n, m, a, False, t)
             for n, m, a, t in itertools.product(SIZES, ("kendall", "spearman"),
                                                 ALTERNATIVES, TIES)]
    for idx, (n, method, alt, exact, ties) in enumerate(grid):
        x, y = make_data(rng, n, ties)
        continuity = idx >= len(SIZES) * len(METHODS) * len(ALTERNATIVES) * len(EXACT) * len(TIES)
        cases.append(dict(case=k, n=n, method=method, alternative=alt,
                          exact="" if exact is None else str(exact).upper(),
                          continuity=str(continuity).upper(), ties=ties))
        for xi, yi in zip(x, y):
            rows.append(dict(case=k, x=xi, y=yi))
        k += 1
    return pd.DataFrame(cases), pd.DataFrame(rows)


def run_r(cases: pd.DataFrame, data: pd.DataFrame) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        cpath, dpath, spath = (os.path.join(tmp, f) for f in
                               ("cases.csv", "data.csv", "run.R"))
        cases.to_csv(cpath, index=False)
        data.to_csv(dpath, index=False, float_format="%.17g")
        with open(spath, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(R_SCRIPT)
        out = subprocess.run(["Rscript", spath, cpath, dpath],
                             capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def compare(cases: pd.DataFrame, data: pd.DataFrame, r_out: dict) -> dict:
    r_by_case = {r["case"]: r for r in r_out["results"]}
    rows = []
    for c in cases.itertuples(index=False):
        d = data[data["case"] == c.case]
        exact = None if c.exact == "" else (c.exact == "TRUE")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            py = cor_test(d["x"].values, d["y"].values, method=c.method,
                          alternative=c.alternative, exact=exact,
                          continuity=(c.continuity == "TRUE"))
        r = r_by_case[c.case]
        rows.append(dict(
            case=c.case, n=c.n, method=c.method, alternative=c.alternative,
            exact=c.exact or "NULL", continuity=c.continuity, ties=bool(c.ties),
            p_python=py["p_value"], p_r=r["p"],
            stat_python=py["statistic"], stat_r=r["statistic"],
            est_python=py["estimate"], est_r=r["estimate"]))
    table = pd.DataFrame(rows)

    def maxdiff(a, b):
        a, b = table[a].astype(float), table[b].astype(float)
        both_inf = np.isinf(a) & np.isinf(b) & (np.sign(a) == np.sign(b))
        d = (a - b).abs()
        d[both_inf] = 0.0
        return float(d.max())

    return dict(
        generated=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        corrplotpy=__version__, environment=r_out["env"],
        cases=int(len(table)),
        cases_without_continuity=int((table["continuity"] == "FALSE").sum()),
        cases_with_continuity=int((table["continuity"] == "TRUE").sum()),
        max_abs_diff_p=maxdiff("p_python", "p_r"),
        max_abs_diff_statistic=maxdiff("stat_python", "stat_r"),
        max_abs_diff_estimate=maxdiff("est_python", "est_r"),
        by_method={m: float((table[table.method == m]["p_python"]
                             - table[table.method == m]["p_r"]).abs().max())
                   for m in METHODS},
        rows=table.to_dict(orient="records"),
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/tests_parity.json")
    args = ap.parse_args()
    cases, data = build_cases()
    summary = compare(cases, data, run_r(cases, data))
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(summary, fh, indent=1, allow_nan=False)
    print("cases: %d | max |dp|: %.3g | max |dstat|: %.3g | max |dest|: %.3g"
          % (summary["cases"], summary["max_abs_diff_p"],
             summary["max_abs_diff_statistic"], summary["max_abs_diff_estimate"]))
    print("R: %s | corrplot %s" % (summary["environment"]["r_version"],
                                   summary["environment"]["corrplot"]))
    for m, v in summary["by_method"].items():
        print("  %-9s max |dp| = %.3g" % (m, v))


if __name__ == "__main__":
    main()
