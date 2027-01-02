"""INDI: similarity-based inference of drug-drug interactions (Gottlieb et al. 2012).

Implemented from the paper's text (Materials and methods); the authors' MATLAB code was never released.

A query drug pair (d1, d2) is scored against the known interactions (d1', d2'). For two drug-drug
similarity measures S1 and S2 the feature is

    F[S1, S2](d1, d2) = max over known (d1', d2') != (d1, d2) of sqrt(S1(d1, d1') * S2(d2, d2'))

With m measures there are m * m features (49 for the paper's seven). A logistic regression
(the paper used MATLAB's glmfit, binomial, logit link) weights the features into one score.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np

__all__ = [
    "assign_folds",
    "auc",
    "best_f1",
    "cross_validate",
    "cv_scores",
    "feature_names",
    "fit_logistic",
    "known_pairs",
    "naive_scores",
    "nonredundant_drugs",
    "pair_features",
    "predict_logistic",
    "read_matrix",
    "read_pairs",
    "roc_curve",
    "sample_negatives",
    "score_all_pairs",
    "write_scores",
]


# ----------------------------------------------------------------------------------------------------------
# Files


def read_matrix(path: str | Path) -> np.ndarray:
    """Read a square matrix of numbers separated by tabs, commas or spaces (no header)."""
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append([float(x) for x in line.replace(",", " ").split()])
    m = np.array(rows, dtype=float)
    if m.ndim != 2 or m.shape[0] != m.shape[1]:
        raise ValueError(f"{path}: expected a square matrix, got shape {m.shape}")
    return m


def read_pairs(path: str | Path) -> np.ndarray:
    """Read drug pairs from a CSV with columns drug1 and drug2 (0-based indices)."""
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or "drug1" not in reader.fieldnames or "drug2" not in reader.fieldnames:
            raise ValueError(f"{path}: expected columns drug1 and drug2")
        pairs = [(int(r["drug1"]), int(r["drug2"])) for r in reader]
    return np.array(pairs, dtype=int).reshape(-1, 2)


def write_scores(pairs: np.ndarray, scores: np.ndarray, out) -> None:
    """Write drug1, drug2, score rows as CSV to an open text file."""
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["drug1", "drug2", "score"])
    for (a, b), s in zip(pairs, scores):
        w.writerow([int(a), int(b), f"{float(s):.6f}"])


# ----------------------------------------------------------------------------------------------------------
# Features


def _check_known(known: np.ndarray) -> np.ndarray:
    k = np.asarray(known)
    if k.ndim != 2 or k.shape[0] != k.shape[1]:
        raise ValueError("the interaction matrix must be square")
    k = k != 0
    if not (k == k.T).all():
        raise ValueError("the interaction matrix must be symmetric")
    if k.diagonal().any():
        raise ValueError("the interaction matrix must have an empty diagonal")
    return k


def known_pairs(known: np.ndarray) -> np.ndarray:
    """The known interactions as rows (a, b) with a < b, in row order."""
    k = _check_known(known)
    a, b = np.nonzero(np.triu(k, 1))
    return np.stack([a, b], axis=1)


def feature_names(names: Sequence[str]) -> list[str]:
    """Names of the m * m features, in the column order of pair_features."""
    return [f"{a}|{b}" for a in names for b in names]


def _neighbour_max(sim: np.ndarray, known: np.ndarray):
    """For each drug a and each drug j: the largest and second largest S[a, i] over the partners i of j,
    and the partner that gives the largest. Lets one known pair be left out without a second pass."""
    n = sim.shape[0]
    top = np.zeros((n, n))
    second = np.zeros((n, n))
    arg = np.full((n, n), -1, dtype=int)
    for j in range(n):
        nb = np.flatnonzero(known[:, j])
        if nb.size == 0:
            continue
        sub = sim[:, nb]
        order = np.argsort(-sub, axis=1, kind="stable")
        first = order[:, 0]
        top[:, j] = sub[np.arange(n), first]
        arg[:, j] = nb[first]
        if nb.size > 1:
            second[:, j] = sub[np.arange(n), order[:, 1]]
    return top, second, arg


def pair_features(
    similarities: Sequence[np.ndarray],
    known: np.ndarray,
    pairs: np.ndarray,
    exclude_self: bool = True,
    chunk: int = 2048,
) -> np.ndarray:
    """Features of each drug pair: one column for every ordered pair of similarity measures.

    similarities: m square matrices over the same drugs.
    known: symmetric 0/1 matrix of known interactions.
    pairs: rows (d1, d2).
    exclude_self: leave a pair's own known interaction out of the maximum (the paper does this
        "for purposes of validation"; without it every known pair scores sqrt(S1(d1,d1) * S2(d2,d2))).

    Column m * i + j holds sqrt(max S_i(d1, d1') * S_j(d2, d2')) over the known interactions (d1', d2'),
    taken in both orders.
    """
    sims = [np.asarray(s, dtype=float) for s in similarities]
    k = _check_known(known)
    n = k.shape[0]
    for s in sims:
        if s.shape != (n, n):
            raise ValueError("every similarity matrix must have the shape of the interaction matrix")
        if (s < 0).any():
            raise ValueError("similarities must not be negative")
    pairs = np.asarray(pairs, dtype=int).reshape(-1, 2)
    if pairs.size and (pairs.min() < 0 or pairs.max() >= n):
        raise ValueError("a pair names a drug outside the matrices")
    if (pairs[:, 0] == pairs[:, 1]).any():
        raise ValueError("a pair must name two different drugs")
    m = len(sims)
    out = np.zeros((len(pairs), m * m))
    tops = [_neighbour_max(s, k) for s in sims]
    for start in range(0, len(pairs), chunk):
        sl = slice(start, start + chunk)
        a, b = pairs[sl, 0], pairs[sl, 1]
        rows = np.arange(len(a))
        own = k[a, b] if exclude_self else np.zeros(len(a), dtype=bool)
        for i, (top, second, arg) in enumerate(tops):
            t = top[a].copy()  # t[r, j] = max over partners i of j of S_i(a, i)
            if own.any():
                r = rows[own]
                # column b: leave out the partner a; column a: leave out the partner b
                t[r, b[own]] = np.where(arg[a[own], b[own]] == a[own], second[a[own], b[own]], top[a[own], b[own]])
                t[r, a[own]] = np.where(arg[a[own], a[own]] == b[own], second[a[own], a[own]], top[a[own], a[own]])
            for j, s2 in enumerate(sims):
                out[sl, m * i + j] = (t * s2[b]).max(axis=1)
    return np.sqrt(out)


# ----------------------------------------------------------------------------------------------------------
# Logistic regression (iteratively reweighted least squares, as MATLAB's glmfit does)


def fit_logistic(x: np.ndarray, y: np.ndarray, max_iter: int = 100, tol: float = 1e-6) -> np.ndarray:
    """Unpenalized logistic regression with an intercept. Returns the coefficients, intercept first.

    Follows glmfit('binomial', 'link', 'logit'): starting values mu = (y + 0.5) / 2, at most 100
    iterations, stop when no coefficient moves by more than 1e-6 relative to its size.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.ndim != 2 or len(x) != len(y):
        raise ValueError("x must be (rows, features) and y one label per row")
    if not np.isin(y, (0, 1)).all() or y.min() == y.max():
        raise ValueError("y must hold both 0 and 1")
    xd = np.column_stack([np.ones(len(x)), x])
    mu = (y + 0.5) / 2
    eta = np.log(mu / (1 - mu))
    beta = np.zeros(xd.shape[1])
    eps = np.finfo(float).eps
    for _ in range(max_iter):
        w = np.maximum(mu * (1 - mu), eps)
        z = eta + (y - mu) / w
        sw = np.sqrt(w)
        new, *_ = np.linalg.lstsq(xd * sw[:, None], z * sw, rcond=None)
        eta = np.clip(xd @ new, -36.0, 36.0)
        mu = 1 / (1 + np.exp(-eta))
        done = np.all(np.abs(new - beta) <= tol * np.maximum(np.sqrt(eps), np.abs(beta)))
        beta = new
        if done:
            break
    return beta


def predict_logistic(beta: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Probability of the positive class for each row of x."""
    x = np.asarray(x, dtype=float)
    eta = beta[0] + x @ beta[1:]
    return 1 / (1 + np.exp(-np.clip(eta, -700, 700)))


# ----------------------------------------------------------------------------------------------------------
# Evaluation


def _midranks(v: np.ndarray) -> np.ndarray:
    order = np.argsort(v, kind="stable")
    sv = v[order]
    change = np.concatenate([[True], sv[1:] != sv[:-1]])
    starts = np.flatnonzero(change)
    ends = np.concatenate([starts[1:], [len(v)]])
    group = np.cumsum(change) - 1
    mid = (starts + ends + 1) / 2.0
    ranks = np.empty(len(v))
    ranks[order] = mid[group]
    return ranks


def auc(scores: Iterable[float], labels: Iterable[int]) -> float:
    """Area under the ROC curve (ties count one half)."""
    s = np.asarray(scores, dtype=float)
    y = np.asarray(labels).astype(bool)
    n1, n0 = int(y.sum()), int((~y).sum())
    if n1 == 0 or n0 == 0:
        raise ValueError("auc needs both classes")
    r = _midranks(s)
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def roc_curve(scores: Iterable[float], labels: Iterable[int]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """False-positive rate, true-positive rate and the score threshold at each distinct score, from
    the strictest threshold down. The first point is (0, 0) with threshold +inf."""
    s = np.asarray(scores, dtype=float)
    y = np.asarray(labels).astype(bool)
    order = np.argsort(-s, kind="stable")
    s, y = s[order], y[order]
    last = np.concatenate([s[1:] != s[:-1], [True]])
    tp = np.cumsum(y)[last]
    fp = np.cumsum(~y)[last]
    fpr = np.concatenate([[0.0], fp / max(1, int((~y).sum()))])
    tpr = np.concatenate([[0.0], tp / max(1, int(y.sum()))])
    return fpr, tpr, np.concatenate([[np.inf], s[last]])


def best_f1(scores: Iterable[float], labels: Iterable[int]) -> dict:
    """The score cutoff with the highest F1 (harmonic mean of precision and recall), with its
    precision and recall. A pair is called positive when its score is at least the cutoff."""
    s = np.asarray(scores, dtype=float)
    y = np.asarray(labels).astype(bool)
    order = np.argsort(-s, kind="stable")
    s, y = s[order], y[order]
    last = np.concatenate([s[1:] != s[:-1], [True]])
    tp = np.cumsum(y)[last].astype(float)
    called = (np.flatnonzero(last) + 1).astype(float)
    precision = tp / called
    recall = tp / max(1, int(y.sum()))
    f1 = np.where(tp > 0, 2 * precision * recall / np.maximum(precision + recall, 1e-300), 0.0)
    i = int(np.argmax(f1))
    return {"cutoff": float(s[last][i]), "f1": float(f1[i]), "precision": float(precision[i]), "recall": float(recall[i])}


# ----------------------------------------------------------------------------------------------------------
# Negative sets, cross validation, prediction


def sample_negatives(
    known: np.ndarray,
    count: int,
    rng: np.random.Generator,
    drugs: Sequence[int] | None = None,
    exclude: np.ndarray | None = None,
) -> np.ndarray:
    """Draw `count` different drug pairs (a < b) that are not known interactions.

    drugs: draw only among these drugs (default: the drugs with at least one known interaction).
    exclude: pairs that must not be drawn (rows a, b).
    """
    k = _check_known(known)
    if drugs is None:
        drugs = np.flatnonzero(k.any(axis=0))
    drugs = np.sort(np.asarray(drugs, dtype=int))
    free = ~k[np.ix_(drugs, drugs)]
    if exclude is not None and len(exclude):
        pos = {int(d): i for i, d in enumerate(drugs)}
        for a, b in np.asarray(exclude, dtype=int):
            if a in pos and b in pos:
                free[pos[a], pos[b]] = free[pos[b], pos[a]] = False
    ia, ib = np.nonzero(np.triu(free, 1))
    if count > len(ia):
        raise ValueError(f"asked for {count} negative pairs, only {len(ia)} exist")
    pick = np.sort(rng.choice(len(ia), size=count, replace=False))
    return np.stack([drugs[ia[pick]], drugs[ib[pick]]], axis=1)


def assign_folds(labels: np.ndarray, folds: int, rng: np.random.Generator) -> np.ndarray:
    """A random fold (0 to folds - 1) for each row, with each class spread evenly over the folds."""
    labels = np.asarray(labels)
    fold = np.empty(len(labels), dtype=int)
    for value in (1, 0):
        rows = np.flatnonzero(labels == value)
        fold[rows] = rng.permutation(len(rows)) % folds
    return fold


def cv_scores(features: np.ndarray, labels: np.ndarray, fold: np.ndarray) -> np.ndarray:
    """Cross-validated scores: each fold is scored by a logistic regression fitted on the others."""
    features = np.asarray(features, dtype=float)
    labels = np.asarray(labels)
    scores = np.empty(len(labels))
    for f in np.unique(fold):
        test = fold == f
        scores[test] = predict_logistic(fit_logistic(features[~test], labels[~test]), features[test])
    return scores


def cross_validate(
    similarities: Sequence[np.ndarray],
    known: np.ndarray,
    rng: np.random.Generator,
    folds: int = 10,
    negative_ratio: float = 1.0,
    drugs: Sequence[int] | None = None,
    hide_test_fold: bool = False,
) -> dict:
    """One k-fold cross validation of INDI on the known interactions and a random negative set.

    The positives are the known interactions among `drugs` (default: every drug with a known
    interaction); the negatives are `negative_ratio` times as many random pairs of those drugs that are
    not known to interact. Each fold trains a logistic regression on the other folds and scores its own.

    hide_test_fold=False (the paper's text): the features are computed once from all known
    interactions, each known pair leaving out only itself.
    hide_test_fold=True: the features of each fold are computed from the training folds' interactions
    only, so a test pair cannot be matched to another test pair.

    Returns pairs, labels, the fold of each pair, the cross-validated scores and the pooled AUC.
    """
    k = _check_known(known)
    if drugs is not None:
        keep = np.zeros(k.shape[0], dtype=bool)
        keep[np.asarray(drugs, dtype=int)] = True
        k = k & keep[:, None] & keep[None, :]
    pos = known_pairs(k)
    if len(pos) < folds:
        raise ValueError(f"{len(pos)} known interactions are too few for {folds} folds")
    universe = np.flatnonzero(k.any(axis=0)) if drugs is None else np.asarray(drugs, dtype=int)
    neg = sample_negatives(k, int(round(negative_ratio * len(pos))), rng, drugs=universe)
    pairs = np.concatenate([pos, neg])
    labels = np.concatenate([np.ones(len(pos), dtype=int), np.zeros(len(neg), dtype=int)])
    fold = assign_folds(labels, folds, rng)
    if not hide_test_fold:
        scores = cv_scores(pair_features(similarities, k, pairs), labels, fold)
    else:
        scores = np.empty(len(pairs))
        for f in range(folds):
            test = fold == f
            kf = k.copy()
            hidden = pairs[test & (labels == 1)]
            kf[hidden[:, 0], hidden[:, 1]] = kf[hidden[:, 1], hidden[:, 0]] = False
            feats = pair_features(similarities, kf, pairs)
            scores[test] = predict_logistic(fit_logistic(feats[~test], labels[~test]), feats[test])
    return {"pairs": pairs, "labels": labels, "fold": fold, "scores": scores, "auc": auc(scores, labels)}


def score_all_pairs(
    similarities: Sequence[np.ndarray],
    known: np.ndarray,
    rng: np.random.Generator,
    negative_drugs: Sequence[int] | None = None,
    features: np.ndarray | None = None,
) -> dict:
    """Score every drug pair that is not a known interaction (the paper's "novel predictions" step).

    Train on all known interactions and an equally sized random negative set, and score the remaining
    pairs; then train again with a second, disjoint negative set to score the first one. The negative
    sets are drawn among `negative_drugs` (default: the drugs with a known interaction).

    features: optional, the output of pair_features for every pair (a < b) in np.triu_indices order,
        to avoid computing it again.

    Returns pairs (a < b, every pair that is not a known interaction) and their scores.
    """
    k = _check_known(known)
    n = k.shape[0]
    ia, ib = np.triu_indices(n, 1)
    if features is None:
        features = pair_features(similarities, k, np.stack([ia, ib], axis=1))
    elif len(features) != len(ia):
        raise ValueError("features must have one row per drug pair")
    is_known = k[ia, ib]
    pairs = np.stack([ia[~is_known], ib[~is_known]], axis=1)
    feats = np.asarray(features[~is_known])
    fpos = np.asarray(features[is_known])
    index = -np.ones((n, n), dtype=int)
    index[pairs[:, 0], pairs[:, 1]] = np.arange(len(pairs))
    neg1 = sample_negatives(k, len(fpos), rng, drugs=negative_drugs)
    neg2 = sample_negatives(k, len(fpos), rng, drugs=negative_drugs, exclude=neg1)
    i1, i2 = index[neg1[:, 0], neg1[:, 1]], index[neg2[:, 0], neg2[:, 1]]
    y = np.concatenate([np.ones(len(fpos), dtype=int), np.zeros(len(fpos), dtype=int)])
    beta1 = fit_logistic(np.concatenate([fpos, feats[i1]]), y)
    beta2 = fit_logistic(np.concatenate([fpos, feats[i2]]), y)
    scores = predict_logistic(beta1, feats)
    scores[i1] = predict_logistic(beta2, feats[i1])
    return {"pairs": pairs, "scores": scores, "coefficients": beta1, "coefficients_second": beta2}


def naive_scores(similarity: np.ndarray, pairs: np.ndarray) -> np.ndarray:
    """The naive predictor of the paper's supplement: the similarity of the two drugs themselves."""
    pairs = np.asarray(pairs, dtype=int).reshape(-1, 2)
    return np.asarray(similarity, dtype=float)[pairs[:, 0], pairs[:, 1]]


def nonredundant_drugs(
    similarity: np.ndarray, drugs: Sequence[int], threshold: float, rng: np.random.Generator
) -> np.ndarray:
    """Remove similar drugs: take the most similar remaining pair, drop one of its two drugs at
    random, and repeat until no pair has a similarity of `threshold` or more."""
    drugs = np.asarray(drugs, dtype=int)
    s = np.asarray(similarity, dtype=float)[np.ix_(drugs, drugs)].copy()
    np.fill_diagonal(s, -np.inf)
    alive = np.ones(len(drugs), dtype=bool)
    while True:
        flat = int(np.argmax(s))
        i, j = divmod(flat, len(drugs))
        if not s[i, j] >= threshold:
            break
        drop = i if rng.random() < 0.5 else j
        alive[drop] = False
        s[drop, :] = -np.inf
        s[:, drop] = -np.inf
    return drugs[alive]
