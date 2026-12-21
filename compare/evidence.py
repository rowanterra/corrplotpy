"""The numbers the documentation quotes, read from the recorded comparisons.

Each figure in the README, the comparison page and the paper that describes
agreement with R comes from a JSON file that a comparison script wrote:

* ``docs/vignette_parity.json``  from ``compare/run_vignette.py``
* ``docs/examples_parity.json``  from ``compare/compare_values.py``
* ``docs/tests_parity.json``     from ``compare/compare_tests.py``
* ``docs/r_environment.json``    from ``compare/run_vignette.py``

The test count comes from running pytest at build time. No number is typed
into the prose by hand.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")


def _load(name: str) -> dict:
    with open(os.path.join(DOCS, name), encoding="utf-8") as fh:
        return json.load(fh)


def sci(x: float) -> str:
    """A number like 7.8e-16 in short scientific form."""
    return "%.1e" % x


def test_run() -> tuple:
    """Run the test suite and return (collected, passed).

    The documentation reports a pass count only from a run it made itself;
    the run takes about a minute.
    """
    out = subprocess.run([sys.executable, "-m", "pytest", "-q",
                          "-p", "no:cacheprovider", os.path.join(ROOT, "tests")],
                         capture_output=True, text=True, cwd=ROOT)
    m = re.search(r"(\d+) passed", out.stdout)
    if not m:
        raise RuntimeError("the test suite did not report a pass count:\n%s%s"
                           % (out.stdout[-2000:], out.stderr[-2000:]))
    passed = int(m.group(1))
    failed = re.search(r"(\d+) failed", out.stdout)
    if failed or out.returncode != 0:
        raise RuntimeError("the test suite failed, so no count is written:\n%s"
                           % out.stdout[-2000:])
    skipped = re.search(r"(\d+) skipped", out.stdout)
    collected = passed + (int(skipped.group(1)) if skipped else 0)
    return collected, passed


def test_count() -> int:
    """Collect the test suite and count it, without running it."""
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only",
                          "-q", os.path.join(ROOT, "tests")],
                         capture_output=True, text=True, cwd=ROOT)
    m = re.search(r"(\d+) tests? collected", out.stdout)
    if out.returncode != 0 or not m:
        raise RuntimeError("pytest could not collect the test suite, so the "
                           "test count is unknown:\n%s%s"
                           % (out.stdout[-2000:], out.stderr[-2000:]))
    return int(m.group(1))


def argument_counts() -> dict:
    """R's arguments in docs/api_mapping.md: named ones with a counterpart,
    the dots (which Python replaces with keywords), and any missing."""
    path = os.path.join(DOCS, "api_mapping.md")
    with open(path, encoding="utf-8") as fh:
        rows = [ln for ln in fh.read().splitlines()
                if ln.startswith("| `") or ln.startswith("| Python only")]
    r_rows = [ln for ln in rows if "Python only" not in ln]
    dots = sum(1 for ln in r_rows if ln.startswith("| `...`"))
    missing = sum(1 for ln in r_rows if "MISSING" in ln)
    return {"named": len(r_rows) - dots, "dots": dots, "missing": missing,
            "python_only": len(rows) - len(r_rows)}


GRID_TOL = 1e-12


@lru_cache(maxsize=None)
def evidence() -> dict:
    vig = _load("vignette_parity.json")
    ex = _load("examples_parity.json")
    tests = _load("tests_parity.json")
    env = _load("r_environment.json")
    _run = test_run()
    return {
        "vig_figures": vig["figures"],
        "vig_compared": vig["compared"],
        "vig_matching": vig["matching"],
        "vig_max": sci(vig["max_abs_diff"]),
        "vig_not_compared": len(vig["not_compared"]),
        "ex_compared": ex["compared"],
        "ex_matching": ex["matching"],
        "ex_max": sci(ex["max_abs_diff"]),
        "grid_cases": tests["cases"],
        # a case agrees when its p-value is within the tolerance the test
        # suite asserts on the whole grid
        "grid_agree": sum(abs(r["p_python"] - r["p_r"]) < GRID_TOL
                          for r in tests["rows"]),
        "grid_tol": sci(GRID_TOL),
        "grid_max_p": sci(tests["max_abs_diff_p"]),
        "grid_max_est": sci(tests["max_abs_diff_estimate"]),
        "grid_sizes": "5 to 100",
        "tests": _run[0],
        "tests_passed": _run[1],
        "arguments": argument_counts()["named"],
        "dots": argument_counts()["dots"],
        "missing": argument_counts()["missing"],
        "python_only": argument_counts()["python_only"],
        "r_version": env["r_version"].split(" (")[0],
        "corrplot": env["corrplot"],
        "platform": env["platform"],
        "recorded": env["recorded"][:10],
    }


def tex_macros(e: dict) -> str:
    """LaTeX macros for the paper, so it reports the recorded numbers."""
    def tex_sci(text: str) -> str:
        mantissa, exponent = text.split("e")
        return r"%s\times10^{%d}" % (mantissa, int(exponent))

    lines = [
        "% Written by compare/evidence.py from the files in docs/. Do not edit.",
        "% The paper reads this file with \\input{../docs/evidence}.",
        r"\newcommand{\evTests}{%d}" % e["tests"],
        r"\newcommand{\evTestsPassed}{%d}" % e["tests_passed"],
        r"\newcommand{\evArguments}{%d}" % e["arguments"],
        r"\newcommand{\evDots}{%d}" % e["dots"],
        r"\newcommand{\evVigFigures}{%d}" % e["vig_figures"],
        r"\newcommand{\evVigCompared}{%d}" % e["vig_compared"],
        r"\newcommand{\evVigMatching}{%d}" % e["vig_matching"],
        r"\newcommand{\evVigNotCompared}{%d}" % e["vig_not_compared"],
        r"\newcommand{\evVigMax}{%s}" % tex_sci(e["vig_max"]),
        r"\newcommand{\evExCompared}{%d}" % e["ex_compared"],
        r"\newcommand{\evExMatching}{%d}" % e["ex_matching"],
        r"\newcommand{\evExMax}{%s}" % tex_sci(e["ex_max"]),
        r"\newcommand{\evGridCases}{%d}" % e["grid_cases"],
        r"\newcommand{\evGridAgree}{%d}" % e["grid_agree"],
        r"\newcommand{\evGridMaxP}{%s}" % tex_sci(e["grid_max_p"]),
        r"\newcommand{\evRVersion}{%s}" % e["r_version"],
        r"\newcommand{\evRecorded}{%s}" % e["recorded"],
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    import sys as _sys
    out = _sys.argv[1] if len(_sys.argv) > 1 else os.path.join(
        ROOT, "docs", "evidence.tex")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(tex_macros(evidence()))
    print("written:", out)
