"""Correlation tests over every pair of columns.

Port of ``R/cor-mtest.R`` from corrplot 0.95, which loops over column pairs
calling ``stats::cor.test``. The three methods follow R's ``cor.test``:
Pearson through the same t statistic and Fisher z interval, Kendall and
Spearman through R's exact null distributions for small samples (see
:mod:`corrplotpy.exact`) and R's tie-corrected asymptotics otherwise. The
comparison script ``compare/compare_tests.py`` records how closely the
p-values agree with R over a grid of cases.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy import stats

from .exact import kendall_exact_limit, pkendall, pspearman

__all__ = ["cor_mtest", "cor_test"]


ALTERNATIVES = ("two.sided", "less", "greater")
METHODS = ("pearson", "kendall", "spearman")


def cor_test(x, y, method: str = "pearson", conf_level: float = 0.95,
             alternative: str = "two.sided", exact=None,
             continuity: bool = False) -> dict:
    """Test one pair of vectors for association.

    R equivalent: ``cor.test(x, y, method, conf.level, alternative)``.

    Parameters
    ----------
    x, y
        Paired samples of the same length. Pairs with a missing value are
        dropped, as R's ``complete.cases`` drops them. An infinite value is
        kept; for Pearson the estimate is then NaN, as in R.
    method
        ``'pearson'``, ``'kendall'``, or ``'spearman'``.
    conf_level
        Confidence level for the interval, Pearson only. Must lie in [0, 1].
    alternative
        ``'two.sided'``, ``'less'`` or ``'greater'``.
    exact
        Use the exact null distribution for Kendall or Spearman. ``None``
        follows R: exact for Kendall below n = 50 and for Spearman up to
        n = 1290, and in both cases only when the data have no ties. When
        ``exact=True`` is requested and the data have ties, the function
        warns and uses the asymptotic distribution, as R does.
    continuity
        Continuity correction on the asymptotic branch of Kendall and
        Spearman, as in R.

    Returns
    -------
    dict
        ``estimate``, ``statistic``, ``p_value``, ``conf_int`` (``None`` when
        the method or the sample size has no interval), and ``method``.

    Raises
    ------
    ValueError
        For an unknown ``method`` or ``alternative``, a ``conf_level``
        outside [0, 1], vectors of different lengths, or too few complete
        observations (fewer than 3 for Pearson, fewer than 2 otherwise).

    Notes
    -----
    The statistic is the one R reports: ``t`` for Pearson; ``T``, the count
    of concordant pairs, for exact Kendall and ``z`` for asymptotic Kendall;
    ``S``, the sum of squared rank differences, for Spearman. Spearman
    p-values use exact enumeration through n = 9, the AS 89 Edgeworth
    approximation for 10 <= n <= 1290, and the t approximation above that.
    """
    if method not in METHODS:
        raise ValueError("method must be one of %s, not %r"
                         % (", ".join(repr(m) for m in METHODS), method))
    if alternative not in ALTERNATIVES:
        raise ValueError("alternative must be one of %s, not %r"
                         % (", ".join(repr(a) for a in ALTERNATIVES),
                            alternative))
    try:
        conf_level = float(conf_level)
    except (TypeError, ValueError):
        raise ValueError("conf_level must be a number in [0, 1]") from None
    if not (0.0 <= conf_level <= 1.0) or not np.isfinite(conf_level):
        raise ValueError("conf_level must be a number in [0, 1], not %r"
                         % conf_level)

    try:
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("x and y must be numeric vectors; %s" % exc) from exc
    if x.ndim != 1 or y.ndim != 1:
        raise ValueError("x and y must be one-dimensional; got shapes %s and %s"
                         % (x.shape, y.shape))
    exact = None if exact is None else bool(exact)
    continuity = bool(continuity)
    if x.shape != y.shape:
        raise ValueError("x and y must have the same length; got %d and %d"
                         % (len(x), len(y)))
    ok = ~(np.isnan(x) | np.isnan(y))
    x, y = x[ok], y[ok]
    n = len(x)
    if n < (3 if method == "pearson" else 2):
        raise ValueError("not enough complete observations for %s: %d"
                         % (method, n))

    if method == "pearson":
        return _pearson(x, y, n, alternative, conf_level)
    if method == "kendall":
        return _kendall(x, y, n, alternative, exact, continuity)
    return _spearman(x, y, n, alternative, exact, continuity)


def _pearson(x, y, n, alternative, conf_level) -> dict:
    with np.errstate(invalid="ignore", divide="ignore"):
        r = float(np.corrcoef(x, y)[0, 1])
    df = n - 2
    if not np.isfinite(r):
        return {"estimate": np.nan, "statistic": np.nan, "p_value": np.nan,
                "conf_int": None, "method": "pearson"}
    if abs(r) >= 1.0:
        stat = float(np.copysign(np.inf, r))
    else:
        stat = float(np.sqrt(df) * r / np.sqrt(1 - r ** 2))
    p = _p_from(stats.t.cdf(stat, df), stats.t.sf(stat, df), alternative)

    conf = None
    if n > 3:
        z = np.arctanh(r)
        sigma = 1 / np.sqrt(n - 3)
        if alternative == "two.sided":
            q = stats.norm.ppf((1 + conf_level) / 2)
            conf = (float(np.tanh(z - q * sigma)), float(np.tanh(z + q * sigma)))
        elif alternative == "greater":
            conf = (float(np.tanh(z - sigma * stats.norm.ppf(conf_level))), 1.0)
        else:
            conf = (-1.0, float(np.tanh(z + sigma * stats.norm.ppf(conf_level))))
    return {"estimate": r, "statistic": stat, "p_value": float(p),
            "conf_int": conf, "method": "pearson"}


def _p_from(lower: float, upper: float, alternative: str) -> float:
    """R's switch on the alternative, given both tails."""
    if alternative == "less":
        return float(lower)
    if alternative == "greater":
        return float(upper)
    return float(2 * min(lower, upper))


def _has_ties(x: np.ndarray) -> bool:
    return len(np.unique(x)) != len(x)


def _tie_counts(x: np.ndarray) -> np.ndarray:
    """Sizes of the tie groups with more than one member, as R's
    ``table(x[duplicated(x)]) + 1``."""
    _, counts = np.unique(x, return_counts=True)
    return counts[counts > 1].astype(float)


def _kendall(x, y, n, alternative, exact, continuity) -> dict:
    """R's Kendall branch: exact below n = 50 without ties, else asymptotic."""
    ties = _has_ties(x) or _has_ties(y)
    with np.errstate(invalid="ignore", divide="ignore"):
        tau = float(stats.kendalltau(x, y).statistic)
    if not np.isfinite(tau):
        return {"estimate": np.nan, "statistic": np.nan, "p_value": np.nan,
                "conf_int": None, "method": "kendall"}

    if exact is None:
        exact = n < kendall_exact_limit
    if exact and not ties:
        q = round((tau + 1) * n * (n - 1) / 4)
        if alternative == "two.sided":
            p = (1 - pkendall(q - 1, n) if q > n * (n - 1) / 4
                 else pkendall(q, n))
            p = min(2 * p, 1.0)
        elif alternative == "greater":
            p = 1 - pkendall(q - 1, n)
        else:
            p = pkendall(q, n)
        return {"estimate": tau, "statistic": float(q), "p_value": float(p),
                "conf_int": None, "method": "kendall"}

    if exact and ties:
        warnings.warn("Cannot compute exact p-value with ties", stacklevel=3)

    # R's tie-corrected asymptotic z, with the same continuity correction
    xt, yt = _tie_counts(x), _tie_counts(y)
    T0 = n * (n - 1) / 2.0
    T1 = np.sum(xt * (xt - 1)) / 2.0
    T2 = np.sum(yt * (yt - 1)) / 2.0
    S = tau * np.sqrt((T0 - T1) * (T0 - T2))
    v0 = n * (n - 1) * (2 * n + 5)
    vt = np.sum(xt * (xt - 1) * (2 * xt + 5))
    vu = np.sum(yt * (yt - 1) * (2 * yt + 5))
    v1 = np.sum(xt * (xt - 1)) * np.sum(yt * (yt - 1))
    v2 = np.sum(xt * (xt - 1) * (xt - 2)) * np.sum(yt * (yt - 1) * (yt - 2))
    var_S = ((v0 - vt - vu) / 18.0 + v1 / (2.0 * n * (n - 1))
             + v2 / (9.0 * n * (n - 1) * (n - 2)))
    if continuity:
        S = np.sign(S) * (abs(S) - 1)
    z = float(S / np.sqrt(var_S))
    p = _p_from(stats.norm.cdf(z), stats.norm.sf(z), alternative)
    return {"estimate": tau, "statistic": z, "p_value": p,
            "conf_int": None, "method": "kendall"}


def _spearman(x, y, n, alternative, exact, continuity) -> dict:
    """R's Spearman branch: exact up to n = 1290 without ties, else asymptotic."""
    ties = _has_ties(x) or _has_ties(y)
    with np.errstate(invalid="ignore", divide="ignore"):
        rho = float(np.corrcoef(stats.rankdata(x), stats.rankdata(y))[0, 1])
    if not np.isfinite(rho):
        return {"estimate": np.nan, "statistic": np.nan, "p_value": np.nan,
                "conf_int": None, "method": "spearman"}
    q = (n ** 3 - n) * (1 - rho) / 6.0

    if exact is None:
        exact = True
    if exact and ties:
        warnings.warn("Cannot compute exact p-value with ties", stacklevel=3)
        exact = False
    use_exact = bool(exact)

    if alternative == "two.sided":
        p = (pspearman(q, n, lower_tail=False, exact=use_exact,
                       continuity=continuity)
             if q > (n ** 3 - n) / 6
             else pspearman(q, n, lower_tail=True, exact=use_exact,
                            continuity=continuity))
        p = min(2 * p, 1.0)
    elif alternative == "greater":
        p = pspearman(q, n, lower_tail=True, exact=use_exact,
                      continuity=continuity)
    else:
        p = pspearman(q, n, lower_tail=False, exact=use_exact,
                      continuity=continuity)

    return {"estimate": rho, "statistic": float(q), "p_value": float(p),
            "conf_int": None, "method": "spearman"}


def _alt(alternative: str) -> str:
    return {"two.sided": "two-sided", "less": "less",
            "greater": "greater"}[alternative]


def cor_mtest(mat, method: str = "pearson", conf_level: float = 0.95,
              alternative: str = "two.sided", exact=None,
              continuity: bool = False) -> dict:
    """P-values and confidence limits for every pair of columns.

    R equivalent: ``cor.mtest(mat, ...)``.

    Parameters
    ----------
    mat
        Data with variables in columns, as an array or a DataFrame.
    method
        ``'pearson'``, ``'kendall'`` or ``'spearman'``. Only Pearson yields
        confidence limits, matching R.
    conf_level
        Confidence level.
    alternative
        ``'two.sided'``, ``'less'`` or ``'greater'``.
    exact, continuity
        Passed through to :func:`cor_test`, as R passes them through to
        ``cor.test``.

    Returns
    -------
    dict
        ``'p'``, ``'lowCI'`` and ``'uppCI'``, each a DataFrame with the
        column names of ``mat``. The diagonal of ``p`` is 0 and the diagonals
        of the interval matrices are 1, as in R.

    Examples
    --------
    >>> from corrplotpy import cor_mtest, mtcars
    >>> res = cor_mtest(mtcars())
    >>> res['p'].shape
    (11, 11)
    """
    if isinstance(mat, dict):
        mat = pd.DataFrame(mat)
    if hasattr(mat, "columns"):
        names = [str(c) for c in mat.columns]
        try:
            values = mat.to_numpy(dtype=float, na_value=np.nan)
        except (TypeError, ValueError) as exc:
            raise ValueError("mat must contain numeric columns; %s" % exc) from exc
    elif hasattr(mat, "values") and hasattr(mat, "index"):
        raise ValueError("mat must be a DataFrame or a two-dimensional array "
                         "with one variable in each column, not a Series")
    else:
        try:
            values = np.asarray(mat, dtype=float)
        except (TypeError, ValueError) as exc:
            raise ValueError("mat must be a numeric matrix with one variable "
                             "in each column") from exc
        if values.ndim != 2:
            raise ValueError("mat must be a two-dimensional matrix with one "
                             "variable in each column; got %d dimension(s)"
                             % values.ndim)
        names = [str(i + 1) for i in range(values.shape[1])]
    need = 3 if method == "pearson" else 2
    if values.ndim != 2 or values.shape[0] < need or values.shape[1] < 2:
        raise ValueError("mat must have at least two columns and at least %d "
                         "rows for %s; got shape %s. Missing values reduce the "
                         "complete observations of a pair further."
                         % (need, method, values.shape))

    n = values.shape[1]
    p = np.full((n, n), np.nan)
    low = np.full((n, n), np.nan)
    upp = np.full((n, n), np.nan)
    np.fill_diagonal(p, 0.0)
    np.fill_diagonal(low, 1.0)
    np.fill_diagonal(upp, 1.0)

    for i in range(n - 1):
        for j in range(i + 1, n):
            res = cor_test(values[:, i], values[:, j], method=method,
                           conf_level=conf_level, alternative=alternative,
                           exact=exact, continuity=continuity)
            p[i, j] = p[j, i] = res["p_value"]
            if res["conf_int"] is not None:
                low[i, j] = low[j, i] = res["conf_int"][0]
                upp[i, j] = upp[j, i] = res["conf_int"][1]

    def frame(a):
        return pd.DataFrame(a, index=names, columns=names)

    return {"p": frame(p), "lowCI": frame(low), "uppCI": frame(upp)}
