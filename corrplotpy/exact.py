"""Exact null distributions for Spearman's rho and Kendall's tau.

R's ``cor.test`` does not use the asymptotic approximation for small samples:
Kendall gets an exact p-value below n = 50 when there are no ties, and
Spearman below n = 1290, by enumeration up to n = 9 and by the AS 89 Edgeworth
series above it. SciPy's ``spearmanr`` is asymptotic throughout and its
``kendalltau`` exact branch counts a different tail, so both are reimplemented
here to R's definitions.

References
----------
Best, D. J. and Roberts, D. E. (1975). Algorithm AS 89: The upper tail
probabilities of Spearman's rho. *Applied Statistics*, 24, 377-379.

Kendall, M. G. (1938). A new measure of rank correlation. *Biometrika*, 30,
81-93. The counting recursion is the one in R's ``ckendall``.
"""

from __future__ import annotations

import math
from functools import lru_cache
from itertools import permutations

import numpy as np
from scipy import stats

__all__ = ["pkendall", "pspearman", "kendall_exact_limit", "spearman_exact_limit"]

# R's cor.test uses the exact distribution below these sample sizes.
kendall_exact_limit = 50
spearman_exact_limit = 1290

# R's prho.c switches from enumeration to the Edgeworth series above this n.
_N_SMALL = 9

# Edgeworth coefficients from AS 89, as they appear in R's prho.c.
_C = (0.2274, 0.2531, 0.1745, 0.0758, 0.1033, 0.3932,
      0.0879, 0.0151, 0.0072, 0.0831, 0.0131, 4.6e-4)


# ----------------------------------------------------------------------
# Kendall
# ----------------------------------------------------------------------
@lru_cache(maxsize=None)
def _kendall_counts(n: int) -> tuple:
    """Number of permutations of ``n`` items with k inversions, k = 0 .. n(n-1)/2.

    This is R's ``ckendall`` recursion, written as a forward convolution.
    """
    # Python integers, so the counts stay exact for any n; the division by
    # n! happens once, in pkendall, as a division of two big integers.
    counts = np.array([1], dtype=object)
    for size in range(2, n + 1):
        new = np.zeros(len(counts) + size - 1, dtype=object)
        for shift in range(size):
            new[shift:shift + len(counts)] += counts
        counts = new
    return tuple(int(c) for c in counts)


def pkendall(q: float, n: int) -> float:
    """R's ``pkendall(q, n)``: the probability that T is at most ``q``.

    Parameters
    ----------
    q
        Value of Kendall's T statistic, the number of concordant pairs.
    n
        Sample size.

    Returns
    -------
    float
    """
    counts = _kendall_counts(n)
    upper = int(np.floor(q))
    if upper < 0:
        return 0.0
    if upper >= len(counts):
        return 1.0
    return sum(counts[:upper + 1]) / math.factorial(n)


# ----------------------------------------------------------------------
# Spearman
# ----------------------------------------------------------------------
@lru_cache(maxsize=None)
def _spearman_distribution(n: int) -> tuple:
    """All attainable values of S under the null, one per permutation.

    S is ``sum (rank_i - i) ** 2``. Enumerating is what R does for n <= 9.
    """
    base = np.arange(1, n + 1)
    values = np.empty(math.factorial(n))
    for k, perm in enumerate(permutations(base)):
        d = base - np.asarray(perm)
        values[k] = float(np.dot(d, d))
    values.sort()
    return tuple(values)


def _prho_exact(is_: float, n: int, lower_tail: bool) -> float:
    """Enumerated tail probability, R's exact branch of ``prho``."""
    values = np.asarray(_spearman_distribution(n))
    if lower_tail:
        hits = np.count_nonzero(values < is_)
    else:
        hits = np.count_nonzero(values >= is_)
    return hits / len(values)


def _prho_edgeworth(is_: float, n: int, lower_tail: bool) -> float:
    """AS 89 Edgeworth series, R's approximate branch of ``prho``."""
    (c1, c2, c3, c4, c5, c6, c7, c8, c9, c10, c11, c12) = _C
    b = 1.0 / n
    x = (6.0 * (is_ - 1) * b / (n * n - 1) - 1.0) * math.sqrt(1.0 / b - 1.0)
    y = x * x
    u = x * b * (c1 + b * (c2 + c3 * b)
                 + y * (-c4 + b * (c5 + c6 * b)
                        - y * b * (c7 + c8 * b
                                   - y * (c9 - c10 * b
                                          + y * b * (c11 - c12 * y)))))
    y = u / math.exp(y / 2.0)
    pv = (-y if lower_tail else y) + (stats.norm.cdf(x) if lower_tail
                                      else stats.norm.sf(x))
    return float(min(max(pv, 0.0), 1.0))


def pspearman(q: float, n: int, lower_tail: bool = True, exact: bool = True,
              continuity: bool = False) -> float:
    """R's ``pspearman(q, n, lower.tail)``.

    Parameters
    ----------
    q
        Value of Spearman's S statistic, ``(n ** 3 - n) * (1 - rho) / 6``.
    n
        Sample size.
    lower_tail
        True for the probability that S is at most ``q``, false for at least.
    exact
        Use the exact distribution. R turns this off when the data have ties.
    continuity
        Apply R's continuity correction, used only on the asymptotic branch.

    Returns
    -------
    float
    """
    if exact and n <= spearman_exact_limit:
        is_ = round(q) + (2 if lower_tail else 0)
        if n <= _N_SMALL:
            return _prho_exact(is_, n, lower_tail)
        return _prho_edgeworth(is_, n, lower_tail)

    # R's asymptotic fallback for very large n
    den = (n * (n * n - 1)) / 6.0
    if continuity:
        den += 1
    r = 1 - q / den
    if n <= 2 or abs(r) >= 1:
        # R's t statistic is infinite here; the tail probability is 0 or 1
        t = math.copysign(math.inf, r) if n > 2 else math.nan
    else:
        t = r / math.sqrt((1 - r * r) / (n - 2))
    if math.isnan(t):
        return math.nan
    return float(stats.t.cdf(t, n - 2) if not lower_tail
                 else stats.t.sf(t, n - 2))
