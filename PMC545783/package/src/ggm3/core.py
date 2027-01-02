"""Sparse graphical Gaussian modelling with three-gene subnetworks (Wille et al. 2004).

Everything here is written from the paper's text. The authors' code was never released.

The paper's two "modified GGM" methods look at every triple of genes i, j, k and ask whether
the correlation between i and j survives conditioning on k:

* ``frequentist_graph``: the largest p-value of the tests rho_ij|k = 0 over all k, adjusted for
  the number of gene pairs; an edge is drawn when the adjusted value is below alpha.
* ``latent_graph``: a probability theta_ij for each edge of a latent random graph, found by the
  fixed-point iteration of the paper's Equation 5. Candidate genes outside the network can be
  attached: they enter the product of Equation 5 with a fixed theta and lower theta_ij when they
  explain the correlation between i and j.

``backward_selection`` is the conventional method the paper compares with: stepwise backward
edge removal in a graphical Gaussian model.
"""

from __future__ import annotations

import numpy as np
from scipy.linalg import solve_triangular
from scipy.stats import chi2

from ._fit import fit_covariance, fit_hybrid, logdet

__all__ = [
    "correlation",
    "lr_pvalue",
    "pairwise_pvalues",
    "triple_pvalues",
    "adjust_pvalues",
    "frequentist_graph",
    "latent_graph",
    "well_attaching",
    "fit_graph",
    "backward_selection",
    "bootstrap_sample",
    "bootstrap_backward_selection",
]


def _as_matrix(x, name="x"):
    a = np.asarray(x, dtype=float)
    if a.ndim != 2:
        raise ValueError(f"{name} must be a 2-D array (observations in rows, genes in columns)")
    if not np.isfinite(a).all():
        raise ValueError(f"{name} holds missing or infinite values")
    return a


def correlation(x, y=None):
    """Pearson correlation of the columns of x (n by q), or of the columns of x with those of y."""
    x = _as_matrix(x)
    n = x.shape[0]
    if n < 4:
        raise ValueError("at least 4 observations are needed")
    xs = x - x.mean(axis=0)
    sx = np.sqrt((xs**2).sum(axis=0))
    if (sx == 0).any():
        raise ValueError("a gene has the same value in every observation")
    xs = xs / sx
    if y is None:
        r = xs.T @ xs
        np.fill_diagonal(r, 1.0)
        return np.clip(r, -1.0, 1.0)
    y = _as_matrix(y, "y")
    if y.shape[0] != n:
        raise ValueError("x and y must have the same number of observations")
    ys = y - y.mean(axis=0)
    sy = np.sqrt((ys**2).sum(axis=0))
    if (sy == 0).any():
        raise ValueError("a candidate gene has the same value in every observation")
    return np.clip(xs.T @ (ys / sy), -1.0, 1.0)


def lr_pvalue(r, n):
    """p-value of the likelihood ratio test that a (partial) correlation r is zero.

    The deviance of removing one edge from a saturated Gaussian model is -n log(1 - r^2), compared
    with chi-squared on 1 degree of freedom (Edwards 2000, the paper's reference 5).
    """
    r2 = np.minimum(np.asarray(r, dtype=float) ** 2, 1.0 - 1e-15)
    return chi2.sf(-n * np.log1p(-r2), 1)


def pairwise_pvalues(x):
    """Correlation matrix and the p-values of sigma_ij = 0 for the columns of x."""
    x = _as_matrix(x)
    r = correlation(x)
    p = lr_pvalue(r, x.shape[0])
    np.fill_diagonal(p, 0.0)
    return r, p


def _partial(r_ij, r_ik, r_jk):
    den = np.sqrt(np.maximum((1.0 - r_ik**2) * (1.0 - r_jk**2), 1e-300))
    return np.clip((r_ij - r_ik * r_jk) / den, -1.0, 1.0)


def triple_pvalues(x, candidates=None):
    """p-values of rho_ij|k = 0 in the three-gene models.

    Returns ``p`` with ``p[i, j, k]`` for k among the q genes of x (entries with k equal to i or j,
    and i equal to j, are NaN). With ``candidates`` (n by m), k runs over the candidate genes and
    the result is q by q by m.
    """
    x = _as_matrix(x)
    n = x.shape[0]
    r = correlation(x)
    if candidates is None:
        q = r.shape[0]
        rho = _partial(r[:, :, None], r[:, None, :], r[None, :, :])
        p = lr_pvalue(rho, n)
        idx = np.arange(q)
        p[idx, idx, :] = np.nan
        p[idx, :, idx] = np.nan
        p[:, idx, idx] = np.nan
        return p
    c = correlation(x, candidates)  # q by m
    rho = _partial(r[:, :, None], c[:, None, :], c[None, :, :])
    p = lr_pvalue(rho, n)
    idx = np.arange(r.shape[0])
    p[idx, idx, :] = np.nan
    return p


def adjust_pvalues(p, method="fdr"):
    """Adjust a vector of p-values: 'fdr' (Benjamini and Hochberg), 'bonferroni', 'holm', 'none'."""
    p = np.asarray(p, dtype=float)
    m = p.size
    if method == "none":
        return p.copy()
    if method == "bonferroni":
        return np.minimum(p * m, 1.0)
    order = np.argsort(p, kind="stable")
    out = np.empty(m)
    if method == "fdr":
        adj = p[order] * m / np.arange(1, m + 1)
        out[order] = np.minimum(np.minimum.accumulate(adj[::-1])[::-1], 1.0)
        return out
    if method == "holm":
        adj = p[order] * (m - np.arange(m))
        out[order] = np.minimum(np.maximum.accumulate(adj), 1.0)
        return out
    raise ValueError(f"unknown adjustment {method!r}")


def frequentist_graph(x, alpha=0.05, adjust="fdr", include_marginal=False):
    """The frequentist modified GGM.

    For each pair i, j: p_max = max over k of the p-value of rho_ij|k = 0; the p_max values of all
    q(q-1)/2 pairs are adjusted (FDR by default); an edge is drawn when the adjusted value is
    below alpha. ``include_marginal`` also puts the p-value of sigma_ij = 0 into the maximum (the
    paper's text does not).

    Returns a dict with the q by q arrays ``correlation``, ``p_max``, ``p_adjusted`` and
    ``adjacency`` (boolean), and ``explained_by`` (the k that gives p_max).
    """
    x = _as_matrix(x)
    q = x.shape[1]
    if q < 3:
        raise ValueError("at least 3 genes are needed")
    r, p0 = pairwise_pvalues(x)
    p = triple_pvalues(x)
    filled = np.where(np.isnan(p), -1.0, p)
    k_max = filled.argmax(axis=2)
    p_max = filled.max(axis=2)
    if include_marginal:
        k_max = np.where(p0 > p_max, -1, k_max)
        p_max = np.maximum(p_max, p0)
    iu = np.triu_indices(q, 1)
    adj = np.zeros((q, q))
    adj[iu] = adjust_pvalues(p_max[iu], adjust)
    adj = adj + adj.T
    np.fill_diagonal(p_max, np.nan)
    np.fill_diagonal(adj, np.nan)
    with np.errstate(invalid="ignore"):
        a = adj < alpha
    np.fill_diagonal(a, False)
    return {"correlation": r, "p_max": p_max, "p_adjusted": adj, "adjacency": a, "explained_by": k_max}


def latent_graph(x, candidates=None, theta0=0.5, theta_candidates=1.0, tol=1e-6, max_iter=1000):
    """The latent random graph modified GGM (the paper's Equation 5).

    theta_ij is iterated as the product over k (not i, j) of
    ``theta_ik * theta_jk * (1 - p_ij|k) + (1 - theta_ik * theta_jk) * (1 - p_ij)``,
    where p_ij|k and p_ij are the p-values of rho_ij|k = 0 and sigma_ij = 0, until the largest
    change is below ``tol``. Candidate genes (columns of ``candidates``) enter the product with
    theta fixed at ``theta_candidates`` and are not re-estimated.

    Returns a dict with ``theta`` (q by q, NaN on the diagonal), ``log_theta`` (its logarithm,
    which still ranks the pairs whose theta rounds to zero), ``iterations`` and ``converged``.
    """
    x = _as_matrix(x)
    q = x.shape[1]
    if q < 3:
        raise ValueError("at least 3 genes are needed")
    if not 0.0 <= theta0 <= 1.0 or not 0.0 <= theta_candidates <= 1.0:
        raise ValueError("theta0 and theta_candidates must lie between 0 and 1")
    _, p0 = pairwise_pvalues(x)
    e0 = 1.0 - p0  # evidence for sigma_ij != 0
    e3 = 1.0 - triple_pvalues(x)  # evidence for rho_ij|k != 0
    log_fixed = np.zeros((q, q))
    if candidates is not None:
        ec = 1.0 - triple_pvalues(x, candidates)
        w = theta_candidates**2
        with np.errstate(divide="ignore"):
            log_fixed = np.log(w * ec + (1.0 - w) * e0[:, :, None]).sum(axis=2)
    theta = np.full((q, q), float(theta0))
    np.fill_diagonal(theta, 0.0)
    idx = np.arange(q)
    converged = False
    it = 0
    for it in range(1, max_iter + 1):
        w = theta[:, None, :] * theta[None, :, :]  # theta_ik * theta_jk
        term = w * e3 + (1.0 - w) * e0[:, :, None]
        term[idx, :, idx] = 1.0
        term[:, idx, idx] = 1.0
        term[idx, idx, :] = 1.0
        with np.errstate(divide="ignore"):
            log_new = np.log(term).sum(axis=2) + log_fixed
        new = np.exp(log_new)
        np.fill_diagonal(new, 0.0)
        change = np.abs(new - theta).max()
        theta = new
        if change < tol:
            converged = True
            break
    out = theta.copy()
    np.fill_diagonal(out, np.nan)
    np.fill_diagonal(log_new, np.nan)
    return {"theta": out, "log_theta": log_new, "iterations": it, "converged": converged}


def well_attaching(x, candidates, pairs, alpha=0.05):
    """For each gene pair (i, j) in ``pairs``, the candidate genes k that explain its correlation:
    those for which rho_ij|k = 0 is accepted (p-value above ``alpha``). Returns a list of index
    arrays, one per pair."""
    p = triple_pvalues(x, candidates)
    return [np.flatnonzero(p[i, j] > alpha) for i, j in pairs]


# --- the conventional GGM: stepwise backward selection ------------------------------------------


def fit_graph(s, adjacency, start=None, tol=1e-10, max_sweeps=10000):
    """Fitted covariance matrix of the graphical Gaussian model with the given graph.

    ``s`` is the sample covariance (or correlation) matrix and ``adjacency`` the q by q boolean
    matrix of the graph's edges. ``start`` is a fit of a model that contains this one.
    """
    s = np.ascontiguousarray(s, dtype=float)
    adj = np.ascontiguousarray(adjacency, dtype=np.bool_)
    w0 = s if start is None else np.ascontiguousarray(start, dtype=float)
    return fit_covariance(s, adj, w0, tol, max_sweeps)


def _edge_deviance(s, clique, i, j, n):
    """Deviance of removing edge i-j, which lies in the single clique ``clique``: the test of the
    partial correlation of i and j given the rest of the clique."""
    idx = sorted(clique)
    k = np.linalg.inv(s[np.ix_(idx, idx)])
    a, b = idx.index(i), idx.index(j)
    r2 = min(k[a, b] ** 2 / (k[a, a] * k[b, b]), 1.0 - 1e-15)
    return -n * np.log1p(-r2)


def _backward_decomposable(s, n, limit, full_path):
    q = s.shape[0]
    cliques = [frozenset(range(q))]
    cache = {}
    adjacency = np.ones((q, q), dtype=bool)
    np.fill_diagonal(adjacency, False)
    selected = None
    order, devs = [], []
    while True:
        count = {}
        owner = {}
        for c in cliques:
            cs = sorted(c)
            for a in range(len(cs)):
                for b in range(a + 1, len(cs)):
                    e = (cs[a], cs[b])
                    count[e] = count.get(e, 0) + 1
                    owner[e] = c
        best = None
        for e, cnt in count.items():
            if cnt != 1:
                continue
            c = owner[e]
            key = (c, e)
            if key not in cache:
                cache[key] = _edge_deviance(s, c, e[0], e[1], n)
            d = cache[key]
            if best is None or d < best[0] or (d == best[0] and e < best[1]):
                best = (d, e, c)
        if best is None:
            break
        d, (i, j), c = best
        if d >= limit and selected is None:
            selected = adjacency.copy()
            if not full_path:
                break
        adjacency[i, j] = adjacency[j, i] = False
        order.append((i, j))
        devs.append(float(d))
        cliques.remove(c)
        for part in (c - {i}, c - {j}):
            if len(part) >= 1 and not any(part <= other for other in cliques):
                cliques.append(part)
        for key in [k for k in cache if k[0] == c]:
            del cache[key]
    if selected is None:
        selected = adjacency.copy()
    return {"adjacency": selected, "removal_order": order, "deviances": devs}


def _backward_unrestricted(s, n, limit, full_path, exhaustive=False, tol=1e-10):
    q = s.shape[0]
    d = np.sqrt(np.diag(s))
    s = np.ascontiguousarray(s / np.outer(d, d))
    adj = np.ones((q, q), dtype=np.bool_)
    np.fill_diagonal(adj, False)
    w = s.copy()
    ld = logdet(w)
    selected = None
    order, devs = [], []
    while adj.any():
        k = np.linalg.inv(w)
        edges = np.argwhere(np.triu(adj, 1))
        r2 = k[edges[:, 0], edges[:, 1]] ** 2 / (k[edges[:, 0], edges[:, 0]] * k[edges[:, 1], edges[:, 1]])
        # the deviance of removing an edge is never below this value, computed from the current
        # fit alone, so edges are refitted in its order until it passes the best refit so far
        bound = -n * np.log1p(-np.minimum(r2, 1.0 - 1e-15))
        best = None
        for c in np.argsort(bound, kind="stable"):
            if best is not None and not exhaustive and bound[c] >= best[0]:
                break
            i, j = int(edges[c, 0]), int(edges[c, 1])
            adj[i, j] = adj[j, i] = False
            w2 = fit_covariance(s, adj, w, tol, 10000)
            adj[i, j] = adj[j, i] = True
            dev = n * (logdet(w2) - ld)
            if best is None or dev < best[0]:
                best = (dev, (i, j), w2)
        dev, (i, j), w2 = best
        if dev >= limit and selected is None:
            selected = adj.copy()
            if not full_path:
                break
        adj[i, j] = adj[j, i] = False
        w = w2
        ld = logdet(w)
        order.append((i, j))
        devs.append(float(dev))
    if selected is None:
        selected = adj.copy()
    return {"adjacency": selected, "removal_order": order, "deviances": devs}


def _backward_newton(s, n, limit, full_path, tol=1e-10):
    """The search of ``_backward_unrestricted`` with bounds from the Newton decrement.

    The fitted covariance matrix is the completion of the sample matrix with the largest
    determinant, and minus its log determinant is a self-concordant function of the covariances
    of the missing edges. For the removal of one more edge, with Newton decrement d at the
    current fit, the deviance lies between n (d - log(1 + d)) and n (-d - log(1 - d)) (Nesterov,
    Introductory Lectures on Convex Optimization, theorem 4.1.13).
    """
    q = s.shape[0]
    sd = np.sqrt(np.diag(s))
    s = np.ascontiguousarray(s / np.outer(sd, sd))
    adj = np.ones((q, q), dtype=np.bool_)
    np.fill_diagonal(adj, False)
    w = s.copy()
    ld = logdet(w)
    selected = None
    order, devs = [], []
    ma, mb = [], []
    skip = streak = 0
    while adj.any():
        k = np.linalg.inv(w)
        edges = np.argwhere(np.triu(adj, 1))
        ea, eb = edges[:, 0], edges[:, 1]
        kij, kii, kjj = k[ea, eb], k[ea, ea], k[eb, eb]
        simple = -n * np.log1p(-np.minimum(kij ** 2 / (kii * kjj), 1.0 - 1e-15))
        by_simple = np.argsort(simple, kind="stable")
        lower, upper = simple.copy(), np.full(len(edges), np.inf)
        chol = None
        if ma:
            a, b = np.array(ma), np.array(mb)
            h0 = k[np.ix_(a, a)] * k[np.ix_(b, b)] + k[np.ix_(a, b)] * k[np.ix_(b, a)]
            try:
                chol = np.linalg.cholesky(h0)
            except np.linalg.LinAlgError:
                chol = None
        else:
            upper = simple.copy()  # one missing edge: the fit is in closed form
        if chol is not None:
            best_upper = np.inf
            for start in range(0, len(edges), 64):
                c = by_simple[start:start + 64]
                if simple[c[0]] >= best_upper:
                    break
                hc = k[np.ix_(a, ea[c])] * k[np.ix_(b, eb[c])] + k[np.ix_(a, eb[c])] * k[np.ix_(b, ea[c])]
                y = solve_triangular(chol, hc, lower=True, check_finite=False)
                schur = kii[c] * kjj[c] + kij[c] ** 2 - (y * y).sum(axis=0)
                ok = schur > 0
                d = np.where(ok, np.abs(kij[c]) * np.sqrt(2.0 / np.where(ok, schur, 1.0)), np.inf)
                # the bounds are exact in theory; the margin covers the rounding of the factor
                lo = n * (d - np.log1p(d)) * (1.0 - 1e-6)
                lower[c] = np.where(ok, np.maximum(simple[c], lo), simple[c])
                small = ok & (d < 1.0)
                upper[c] = np.where(small, n * (-d - np.log1p(-np.where(small, d, 0.0))) * (1.0 + 1e-6), np.inf)
                best_upper = min(best_upper, float(upper[c].min()))
        best_upper = float(upper.min())
        if np.isfinite(best_upper):
            cand = [int(c) for c in by_simple if lower[c] <= best_upper]
        else:
            cand = None
        best = None
        for c in (cand if cand is not None else by_simple):
            if cand is None and best is not None and simple[c] >= best[0]:
                break
            i, j = int(ea[c]), int(eb[c])
            adj[i, j] = adj[j, i] = False
            r = len(ma) + 1
            # a Newton step costs about as much as (r / 150) ** 3 sweeps; each time the sweeps
            # do not finish a fit, twice as many of the next fits (at most 32) go to the Newton
            # steps at once
            cap = 0 if skip > 0 else int(min(200.0, 8.0 * max(1.0, (r / 150.0) ** 3)))
            w2, by_sweeps = fit_hybrid(s, adj, w, tol, 10000, cap)
            if skip > 0:
                skip -= 1
            elif by_sweeps:
                streak = 0
            else:
                streak = min(streak + 1, 5)
                skip = 2 ** streak
            adj[i, j] = adj[j, i] = True
            dev = n * (logdet(w2) - ld)
            if best is None or dev < best[0]:
                best = (dev, (i, j), w2)
        dev, (i, j), w2 = best
        if dev >= limit and selected is None:
            selected = adj.copy()
            if not full_path:
                break
        adj[i, j] = adj[j, i] = False
        ma.append(i)
        mb.append(j)
        w = w2
        ld = logdet(w)
        order.append((i, j))
        devs.append(float(dev))
    if selected is None:
        selected = adj.copy()
    return {"adjacency": selected, "removal_order": order, "deviances": devs}


def backward_selection(s, n, criterion="bic", alpha=0.05, full_path=False, decomposable=False,
                       exhaustive=False, tol=1e-10, newton=False):
    """Stepwise backward edge removal in a graphical Gaussian model.

    Starts from the complete graph on the q variables of the covariance (or correlation) matrix
    ``s`` of ``n`` observations. At each step the edge whose removal raises the deviance least is
    removed, while that improves the criterion: 'bic' (deviance below log n), 'aic' (below 2) or
    'test' (likelihood ratio p-value above ``alpha``). With ``full_path`` the removal goes on to
    the empty graph, which ranks every edge.

    By default every edge is a candidate at every step and each candidate model is fitted by
    iterative proportional fitting. Candidates are refitted in the order of a lower bound of
    their deviance and the search of a step stops when the bound passes the best refit;
    ``exhaustive`` refits every edge instead. With ``decomposable`` only edges that lie in exactly
    one clique are candidates, so every model on the way is decomposable and no iterative fit is
    needed. ``tol`` is the stopping rule of the iterative fit (largest change of the fitted
    covariance in one sweep).

    ``newton=True`` makes the same search in another way, which is much faster when variables
    are nearly collinear and the sweeps of the fit converge slowly. The Newton decrement of each
    candidate gives a lower and an upper bound of its deviance, only the candidates that these
    bounds do not separate are refitted, and a fit that the sweeps do not finish soon is finished
    by Newton steps.

    Returns a dict with ``adjacency`` (the selected model), ``removal_order`` (list of (i, j) in
    order of removal, all of them with ``full_path``) and ``deviances`` (the deviance of each
    removal).
    """
    s = np.asarray(s, dtype=float)
    q = s.shape[0]
    if s.shape != (q, q):
        raise ValueError("s must be a square matrix")
    if n <= q:
        raise ValueError("backward selection from the full model needs more observations than genes")
    limit = {"bic": np.log(n), "aic": 2.0, "test": chi2.isf(alpha, 1)}.get(criterion)
    if limit is None:
        raise ValueError(f"unknown criterion {criterion!r}")
    if decomposable:
        return _backward_decomposable(s, n, limit, full_path)
    if newton:
        return _backward_newton(s, n, limit, full_path, tol=tol)
    return _backward_unrestricted(s, n, limit, full_path, exhaustive=exhaustive, tol=tol)


def bootstrap_sample(x, rng):
    """One bootstrap sample of the rows of x whose covariance matrix has full rank."""
    n, q = x.shape
    while True:
        rows = rng.integers(0, n, n)
        if np.linalg.matrix_rank(np.cov(x[rows], rowvar=False)) == q:
            return rows


def bootstrap_backward_selection(x, n_boot=100, seed=0, criterion="bic", alpha=0.05,
                                 decomposable=False):
    """Share of bootstrap samples (observations drawn with replacement) in which backward
    selection keeps each edge. Replicate b uses the random stream ``[seed, b]``, so replicates can
    be run apart. Returns a q by q array with NaN on the diagonal."""
    x = _as_matrix(x)
    n, q = x.shape
    counts = np.zeros((q, q))
    for b in range(n_boot):
        rows = bootstrap_sample(x, np.random.default_rng([seed, b]))
        s = np.cov(x[rows], rowvar=False)
        counts += backward_selection(s, n, criterion=criterion, alpha=alpha,
                                     decomposable=decomposable)["adjacency"]
    out = counts / n_boot
    np.fill_diagonal(out, np.nan)
    return out
