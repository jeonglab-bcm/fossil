"""Maximum likelihood fit of a graphical Gaussian model with a given graph.

The fit is the regression form of iterative proportional fitting (Hastie, Tibshirani and Friedman,
The Elements of Statistical Learning, Algorithm 17.1): each variable in turn is regressed on its
neighbours in the graph, with the current fitted covariances among the neighbours, until the fitted
covariance matrix stops changing. With numba installed the loop is compiled; without it the same
code runs in plain Python and NumPy, more slowly.

The sweeps converge slowly when some variables are nearly collinear. ``fit_newton`` reaches the
same fit by Newton steps on the covariances of the missing edges (the fitted matrix is the
completion of the sample matrix with the largest determinant, Dempster 1972), and ``fit_hybrid``
changes to it when the sweeps have not converged after a given number.
"""

from __future__ import annotations

import numpy as np
from scipy.linalg import cho_factor, cho_solve

try:  # pragma: no cover - which branch runs depends on the environment
    from numba import njit

    HAVE_NUMBA = True
except Exception:  # pragma: no cover
    HAVE_NUMBA = False

    def njit(*args, **kwargs):
        def wrap(f):
            return f

        return wrap(args[0]) if args and callable(args[0]) else wrap


@njit(cache=True)
def _solve(a, b, m):
    """Solve the m by m symmetric positive definite system a x = b by Cholesky; a, b are scratch."""
    for c in range(m):
        s = a[c, c]
        for k in range(c):
            s -= a[c, k] * a[c, k]
        if s <= 0.0:
            s = 1e-300
        d = np.sqrt(s)
        a[c, c] = d
        for r in range(c + 1, m):
            s = a[r, c]
            for k in range(c):
                s -= a[r, k] * a[c, k]
            a[r, c] = s / d
    for r in range(m):
        s = b[r]
        for k in range(r):
            s -= a[r, k] * b[k]
        b[r] = s / a[r, r]
    for r in range(m - 1, -1, -1):
        s = b[r]
        for k in range(r + 1, m):
            s -= a[k, r] * b[k]
        b[r] = s / a[r, r]


def fit_covariance(s, adj, w0, tol, max_sweeps):
    """Fitted covariance matrix of the graphical Gaussian model with adjacency ``adj`` for the
    sample covariance ``s``, started from ``w0`` (``s`` itself, or the fit of a larger model)."""
    return _sweeps(s, adj, w0, tol, max_sweeps)[0]


def fit_newton(s, adj, w0, tol, max_iter=50):
    """The same fit by Newton steps. Returns the fitted matrix, or None when a step fails.

    Stops when the largest change of a covariance is below ``tol``, or when the step can raise
    the log determinant by less than 1e-14, which is the rounding of the log determinant itself.
    """
    q = s.shape[0]
    iu = np.triu_indices(q, 1)
    miss = ~adj[iu]
    a, b = iu[0][miss], iu[1][miss]
    w = np.where(adj | np.eye(q, dtype=np.bool_), s, w0)
    if a.size == 0:
        return w
    try:
        ld = 2.0 * np.log(np.diag(np.linalg.cholesky(w))).sum()
    except np.linalg.LinAlgError:
        return None
    for _ in range(max_iter):
        k = np.linalg.inv(w)
        g = k[a, b]
        h = k[np.ix_(a, a)] * k[np.ix_(b, b)] + k[np.ix_(a, b)] * k[np.ix_(b, a)]
        try:
            d = cho_solve(cho_factor(h, lower=True, check_finite=False), g, check_finite=False)
        except (np.linalg.LinAlgError, ValueError):
            return None
        gain = float(g @ d)
        if not np.isfinite(gain):
            return None
        if gain < 1e-14 or np.abs(d).max() < tol:
            return w
        step = 1.0
        while True:
            w2 = w.copy()
            w2[a, b] += step * d
            w2[b, a] = w2[a, b]
            try:
                ld2 = 2.0 * np.log(np.diag(np.linalg.cholesky(w2))).sum()
            except np.linalg.LinAlgError:
                ld2 = -np.inf
            if ld2 >= ld - 1e-12:
                break
            step /= 2.0
            if step < 1e-6:
                return None
        w, ld = w2, ld2
    return None


def fit_hybrid(s, adj, w0, tol, max_sweeps, newton_after):
    """Sweeps first; Newton steps when ``newton_after`` sweeps have not converged. Returns the
    fit and whether the sweeps alone reached it."""
    w = w0
    if newton_after > 0:
        w, done = _sweeps(s, adj, w0, tol, min(newton_after, max_sweeps))
        if done:
            return w, True
    w2 = fit_newton(s, adj, w, tol)
    return (w2 if w2 is not None else _sweeps(s, adj, w, tol, max_sweeps)[0]), False


@njit(cache=True)
def _sweeps(s, adj, w0, tol, max_sweeps):
    q = s.shape[0]
    w = w0.copy()
    nb = np.empty(q, dtype=np.int64)
    a = np.empty((q, q))
    b = np.empty(q)
    col = np.empty(q)
    for _ in range(max_sweeps):
        delta = 0.0
        for j in range(q):
            m = 0
            for k in range(q):
                if adj[j, k]:
                    nb[m] = k
                    m += 1
            for r in range(m):
                b[r] = s[nb[r], j]
                for c in range(r + 1):
                    a[r, c] = w[nb[r], nb[c]]
            _solve(a, b, m)
            for i in range(q):
                if i == j:
                    continue
                v = 0.0
                for r in range(m):
                    v += w[i, nb[r]] * b[r]
                col[i] = v
            for i in range(q):
                if i == j:
                    continue
                d = abs(w[i, j] - col[i])
                if d > delta:
                    delta = d
                w[i, j] = col[i]
                w[j, i] = col[i]
        if delta < tol:
            return w, True
    return w, False


@njit(cache=True)
def logdet(w):
    """Log determinant of a symmetric positive definite matrix."""
    q = w.shape[0]
    a = w.copy()
    out = 0.0
    for c in range(q):
        s = a[c, c]
        for k in range(c):
            s -= a[c, k] * a[c, k]
        if s <= 0.0:
            s = 1e-300
        d = np.sqrt(s)
        a[c, c] = d
        out += 2.0 * np.log(d)
        for r in range(c + 1, q):
            t = a[r, c]
            for k in range(c):
                t -= a[r, k] * a[c, k]
            a[r, c] = t / d
    return out
