"""Matrix reordering.

Port of ``R/corrMatOrder.R`` from corrplot 0.95: angular order of the
eigenvectors (AOE), first principal component (FPC), hierarchical clustering
and alphabetical order.

Two details needed explicit handling. The eigen decomposition uses LAPACK's
``dsyevr`` through ``scipy.linalg.eigh(driver='evr')``, the routine that
``base::eigen`` calls, which matched R's eigenvector signs in the recorded
environment; the signs remain a property of the LAPACK build, and
``eigen_sign`` normalizes them on request. The clustering methods are mapped
onto the SciPy linkage that produces R's merge sequence, including the
distance transforms R applies internally for ``ward.D``, ``median``, and
``centroid``.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np
from scipy.cluster.hierarchy import cut_tree, leaves_list, linkage
from scipy.linalg import eigh
from scipy.spatial.distance import squareform

__all__ = ["corrMatOrder", "HCLUST_METHODS", "hclust_linkage"]

HCLUST_METHODS = ("complete", "ward", "ward.D", "ward.D2", "single",
                  "average", "mcquitty", "median", "centroid")

# R hclust method -> (SciPy method, transform applied to the distances first)
#
# R's ward.D, median and centroid apply the Lance-Williams update to the
# distances as given, while SciPy's ward, median and centroid apply it to
# squared distances. Feeding SciPy the square root of the input reproduces
# R's merge sequence for those three; the merge heights differ by a square,
# which does not affect leaf order or cluster membership.
_SCIPY_METHOD = {
    "complete": ("complete", None),
    "single": ("single", None),
    "average": ("average", None),
    "mcquitty": ("weighted", None),
    "ward": ("ward", "sqrt"),
    "ward.D": ("ward", "sqrt"),
    "ward.D2": ("ward", None),
    "median": ("median", "sqrt"),
    "centroid": ("centroid", "sqrt"),
}


def _as_dist(corr: np.ndarray) -> np.ndarray:
    """R's ``as.dist(1 - corr)``: the lower triangle as a condensed vector.

    ``as.dist`` reads the lower triangle only, so an asymmetric matrix is
    clustered on its lower triangle, as R does. The upper triangle has no
    effect.
    """
    d = 1.0 - np.asarray(corr, dtype=float)
    low = np.tril(d, -1)
    return squareform(low + low.T, checks=False)


def _require_symmetric(corr: np.ndarray, what: str) -> None:
    """AOE and FPC use eigen(corr), which R only defines for a symmetric
    real matrix; an asymmetric one makes R's eigen() return complex
    vectors. corrplotpy raises an error instead of symmetrizing the matrix."""
    if corr.shape[0] != corr.shape[1]:
        raise ValueError("%s requires a square matrix; got shape %s"
                         % (what, corr.shape))
    if not np.allclose(corr, corr.T, atol=1e-8, equal_nan=True):
        raise ValueError("%s requires a symmetric matrix; the matrix given "
                         "is not symmetric" % what)


def hclust_linkage(corr, method: str = "complete") -> np.ndarray:
    """Cluster ``1 - corr`` the way R's ``hclust`` does.

    Parameters
    ----------
    corr
        Square correlation-like matrix.
    method
        One of :data:`HCLUST_METHODS`.

    Returns
    -------
    numpy.ndarray
        SciPy linkage matrix.
    """
    if method not in _SCIPY_METHOD:
        raise ValueError("'method' should be one of %s" % ", ".join(HCLUST_METHODS))
    scipy_method, transform = _SCIPY_METHOD[method]
    values = np.asarray(corr, dtype=float)
    if values.ndim != 2 or values.shape[0] != values.shape[1] or values.size == 0:
        raise ValueError("corr must be a non-empty square matrix; got shape %s"
                         % (values.shape,))
    d = _as_dist(values)
    if not np.all(np.isfinite(d)):
        # R fails inside hclust() here; a constant column gives NaN in corr()
        raise ValueError("hclust needs a matrix without missing values; "
                         "a constant variable gives NaN in corr()")
    if transform == "sqrt":
        d = np.sqrt(np.clip(d, 0, None))
    return linkage(d, method=scipy_method)


def _eigen_vectors(corr: np.ndarray, eigen_sign: str = "lapack") -> np.ndarray:
    """R's ``eigen(corr)$vectors``: eigenvalues descending, dsyevr signs.

    An eigenvector is only defined up to its sign, and LAPACK does not fix
    one, so R's own AOE and FPC orders depend on the LAPACK build R was
    compiled against. ``eigen_sign`` selects the sign convention:

    ``'lapack'``
        Take the signs LAPACK returns, which is what R does. Matches R on the
        same machine most of the time, and can come out reversed otherwise.
    ``'max_abs'``
        Force the largest-magnitude loading of each vector positive. Machine
        independent, at the cost of sometimes disagreeing with R by a
        reversal.
    ``'sum'``
        Force the sum of each vector positive. Also removes the reversal.
    """
    corr = np.asarray(corr, dtype=float)
    _require_symmetric(corr, "an eigenvector order (AOE or FPC)")
    _, vecs = eigh(corr, driver="evr")
    vecs = vecs[:, ::-1]
    if eigen_sign == "lapack":
        return vecs
    if eigen_sign == "max_abs":
        signs = np.sign(vecs[np.argmax(np.abs(vecs), axis=0), np.arange(vecs.shape[1])])
    elif eigen_sign == "sum":
        signs = np.sign(vecs.sum(axis=0))
    else:
        raise ValueError("eigen_sign must be 'lapack', 'max_abs' or 'sum'; "
                         "got %r" % (eigen_sign,))
    signs[signs == 0] = 1.0
    return vecs * signs


def reorder_using_aoe(corr, eigen_sign: str = "lapack") -> np.ndarray:
    """Angular order of the first two eigenvectors.

    Parameters
    ----------
    corr
        Square correlation matrix.
    eigen_sign
        Sign convention, see :func:`_eigen_vectors`.

    Returns
    -------
    numpy.ndarray
        Zero-based permutation.
    """
    if corr.shape[0] < 2:
        return np.arange(corr.shape[0])
    vecs = _eigen_vectors(corr, eigen_sign)[:, :2]
    e1, e2 = vecs[:, 0], vecs[:, 1]
    with np.errstate(divide="ignore", invalid="ignore"):
        alpha = np.where(e1 > 0, np.arctan(e2 / e1), np.arctan(e2 / e1) + np.pi)
    return np.argsort(alpha, kind="stable")


def reorder_using_fpc(corr, eigen_sign: str = "lapack") -> np.ndarray:
    """Order by loading on the first principal component.

    Parameters
    ----------
    corr
        Square correlation matrix.
    eigen_sign
        Sign convention, see :func:`_eigen_vectors`.

    Returns
    -------
    numpy.ndarray
        Zero-based permutation.
    """
    if corr.shape[0] < 2:
        return np.arange(corr.shape[0])
    e1 = _eigen_vectors(corr, eigen_sign)[:, 0]
    return np.argsort(e1, kind="stable")


def reorder_using_hclust(corr, hclust_method: str = "complete") -> np.ndarray:
    """Order by the leaf sequence of a dendrogram built on ``1 - corr``.

    Returns
    -------
    numpy.ndarray
        Zero-based permutation.
    """
    if np.asarray(corr).shape[0] < 2:
        return np.arange(np.asarray(corr).shape[0])
    return leaves_list(hclust_linkage(corr, hclust_method))


def _r_collation_key(s: str):
    """Approximate R's default locale collation for ``sort()``.

    In an en_US locale R sorts case-insensitively first and uses case only to
    break ties, which is not what Python's codepoint order does.
    """
    return (str(s).lower(), str(s))


def reorder_alphabet(names: Sequence[str]) -> np.ndarray:
    """Alphabetical order of the row names.

    Returns
    -------
    numpy.ndarray
        Zero-based permutation.
    """
    names = list(names)
    return np.array(sorted(range(len(names)), key=lambda i: _r_collation_key(names[i])))


def corrMatOrder(corr, order: str = "AOE", hclust_method: str = "complete",
                 names: Sequence[str] | None = None,
                 eigen_sign: str = "lapack") -> np.ndarray:
    """Order the variables of a correlation matrix.

    R equivalent: ``corrMatOrder(corr, order, hclust.method)``.

    Parameters
    ----------
    corr
        Square correlation matrix, as an array or a pandas DataFrame.
    order
        ``'AOE'``, ``'FPC'``, ``'hclust'`` or ``'alphabet'``.
    hclust_method
        Linkage used when ``order='hclust'``. One of :data:`HCLUST_METHODS`.
    names
        Row names, needed only for ``order='alphabet'``. Taken from a
        DataFrame index when not given.
    eigen_sign
        Sign convention for AOE and FPC: ``'lapack'`` (R's behavior),
        ``'max_abs'`` or ``'sum'`` (a fixed sign, so no reversal between
        LAPACK builds).

    Returns
    -------
    numpy.ndarray
        Zero-based permutation. R returns one-based indices; add 1 to compare.

    Notes
    -----
    R's ``corrMatOrder`` returns character names for ``order='alphabet'`` and
    integer positions otherwise. This function always returns positions, which
    index a NumPy array or a DataFrame's ``.iloc`` directly.

    AOE and FPC depend on eigenvector signs, which LAPACK leaves arbitrary,
    so those two orders are only defined up to a reversal. Pass
    ``eigen_sign='max_abs'`` to fix the signs; a matrix with repeated
    eigenvalues can still order differently.
    """
    is_frame = hasattr(corr, "columns") and hasattr(corr, "values")
    if names is None and is_frame:
        names = list(corr.index)
    values = np.asarray(corr.values if is_frame else corr, dtype=float)
    if values.ndim != 2 or values.shape[0] != values.shape[1] or values.size == 0:
        raise ValueError("corr must be a non-empty square matrix; got shape %s"
                         % (values.shape,))
    if names is not None:
        names = [str(v) for v in np.atleast_1d(np.asarray(names, dtype=object))]
        if len(names) != values.shape[0]:
            raise ValueError("names must have one entry per variable, %d; "
                             "got %d" % (values.shape[0], len(names)))

    if order == "AOE":
        return reorder_using_aoe(values, eigen_sign)
    if order == "FPC":
        return reorder_using_fpc(values, eigen_sign)
    if order == "hclust":
        return reorder_using_hclust(values, hclust_method)
    if order == "alphabet":
        if names is None:
            names = [str(i + 1) for i in range(values.shape[0])]
        return reorder_alphabet(names)
    raise ValueError("order must be one of 'AOE', 'FPC', 'hclust', "
                     "'alphabet'; got %r" % (order,))


def cutree_order(corr, k: int, method: str = "complete"):
    """Cluster memberships and their run lengths in dendrogram order.

    Used by :func:`corrplotpy.rect.corrRect_hclust`, matching R's
    ``cutree(tree, k)`` followed by ``table(hc)[unique(hc[tree$order])]``.

    Returns
    -------
    tuple
        ``(memberships, cluster_sizes_in_leaf_order)``.
    """
    values = np.asarray(getattr(corr, "values", corr), dtype=float)
    n = values.shape[0]
    if n == 1:
        # one variable is one cluster; there is no tree to cut
        return np.array([1]), np.array([1])
    z = hclust_linkage(values, method)
    # cut_tree cuts after n - k merges, as R's cutree(tree, k) does, so
    # tied merge heights still give exactly k clusters; fcluster's
    # maxclust criterion can return fewer when heights tie
    membership = cut_tree(z, n_clusters=k).ravel() + 1
    order = leaves_list(z)
    seen, sizes = [], []
    for lab in membership[order]:
        if lab not in seen:
            seen.append(lab)
            sizes.append(int(np.sum(membership == lab)))
    return membership, np.array(sizes)
