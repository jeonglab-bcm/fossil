"""Hypothesis tests for the gap between our ROC curves and the paper's (one input changed at a time).

    python hypotheses.py INPUTS FEATURES.npz OUT.json [JOBS]

All on the first repeat's 1,500 + 1,500 pairs at 50% unlabelled (2 folds), the setting of Fig. 3,
scored by the pooled area under the ROC curve and the TPR at FPR 0.09:

  baseline           our pipeline as in experiments.py
  random_negatives   non-SGI pairs drawn from all gene pairs of the network, not from tested pairs
  ppi_all            every physical interaction in the release (except Gavin and Ho) as the PPI part
  inverse_weights    1 / W of eq. 2 as the tie strength (W read as a distance)
  no_log             features z-scored without the log transform
  median_sigma       SSL with sigma = the median distance (no selection on the training labels)
  alpha_0.5          SSL with alpha = 0.5
  genetic_other      our network plus the genetic interactions of other papers (BioGRID's genetic rows,
                     Tong 2004 excluded): many Tong SGI pairs are reported again there, so labels
                     become edges
  genetic_other_no_tong_pairs   the same with every Tong SGI pair removed from the added edges
  genetic_all        our network plus every genetic interaction, Tong 2004 included
  genetic_other_settings   on the genetic_other network, why SVM stays ahead of SSL: SSL with sigma =
                     the median distance, SSL with alpha = 0.5, and both classifiers on 4 features only
                     (average and absolute difference of the weighted degree, mutual neighbours and
                     the hop count), the reviewer's quick test
  gene_identity      SVM and SSL on one-hot gene identity (which genes form the pair), no network
  weight_scale       Fig. 6 scale: median edge weight, the SGI pairs' median weighted degree (average and
                     absolute difference; Figs S18 and S20 give the published medians) and its 99th
                     percentile, with expression as is, standardized per gene, and scaled to unit length
  four_features_methods   both classifiers on the reviewer's 4 features, on the Methods network
  svm_grid_libsvm_guide   SVM with the grid of the LIBSVM guide the supplement cites (C 2^-5..2^15,
                     gamma 2^-15..2^3)
  oracle_settings    leakage through tuning: sigma (SSL) and C, gamma (SVM) chosen on the test labels
  convergence        label spreading iterated 10 to 10,000 times against its closed form; SVM at
                     tolerance 1e-3 (LIBSVM's default) and 1e-5
  expression_sets    the weights rebuilt without each of the four expression sets in turn (the paper has
                     10 conditions we lack; this is how much 7 to 17 conditions move the result)
  gene_identity_sizes   one-hot gene identity at 20, 50 and 80% unlabelled
  all_pairs_scored   leakage through scoring: the ROC over all 3,000 sampled pairs, the labelled ones
                     included, at 20, 50 and 80% unlabelled; SSL at alpha 0.99 and 0.5
  binary_medians     the SGI pairs' median of each binary-network property (as normalized centralities)
                     on the Methods network, on every physical interaction plus complexes, and with
                     genetic interactions: Figs S17-S32 give the published medians
  alpha_scan         alpha, which the paper leaves open, at 9 values from 0.1 to 0.99 (sigma chosen on
                     the training labels each time), at 20, 50 and 80% unlabelled and over every fold:
                     the area on the test pairs; over all 3,000 sampled pairs in each round; and over
                     all pairs with each pair's soft label averaged over the rounds of the
                     cross-validation (every pair is labelled in some rounds and unlabelled in the
                     others), with the TPR at five FPRs. The same for the SVM's decision values, and
                     for SSL on the binary network at 50%. Also the best (alpha, sigma) chosen on the
                     test labels at 50% (63 combinations), which bounds what these two settings can give
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from fgnssl import classify as K, fgn, network as N, ssl


def evaluate(F, lab, seed, scale=True, sigma_mode="select", alpha=ssl.ALPHA_DEFAULT):
    rng = np.random.default_rng(seed + 1000)
    n = len(lab) // 2
    parts = [np.r_[a, b] for a, b in zip(np.array_split(rng.permutation(n), 2),
                                           np.array_split(rng.permutation(n) + n, 2))]
    X = K.scale_features(F) if scale else (F - F.mean(0)) / np.where(F.std(0) == 0, 1, F.std(0))
    out = {}
    for method in ("ssl", "svm"):
        scores, labels = [], []
        for f in range(2):
            test, train = parts[f], parts[1 - f]
            if method == "ssl":
                yy = lab.copy()
                yy[test] = -1
                sig = ssl.select_sigma(X, yy, seed=seed, alpha=alpha) if sigma_mode == "select" else None
                s = ssl.label_spreading(X, yy, sigma=sig, alpha=alpha)[test]
            else:
                s, _, _ = K.svm_scores(X[train], lab[train], X[test], seed=seed)
            scores.append(np.argsort(np.argsort(s, kind="mergesort"), kind="mergesort") / (len(s) - 1))
            labels.append(lab[test])
        fpr, tpr = K.roc_curve(np.concatenate(scores), np.concatenate(labels))
        out[method] = {"auc": round(K.auc(fpr, tpr), 4), "tpr_at_0.09": round(K.tpr_at(fpr, tpr, 0.09), 4)}
    return out


SIZES = {"unlabelled20": (5, "train_rest"), "unlabelled50": (2, "train_rest"), "unlabelled80": (5, "train_one")}


def evaluate_sizes(F, lab, seed, scale=True, alphas=(ssl.ALPHA_DEFAULT,), svm=True):
    """SSL and SVM at the three training sizes of Figs 2-4 (the first two folds of each), with the area
    under the ROC curve on the test pairs and on all sampled pairs, the labelled ones included."""
    from sklearn.svm import SVC
    rng = np.random.default_rng(seed + 2000)
    n = len(lab) // 2
    X = K.scale_features(F) if scale else (F - F.mean(0)) / np.where(F.std(0) == 0, 1, F.std(0))
    out = {}
    for setting, (k, mode) in SIZES.items():
        parts = [np.r_[a, b] for a, b in zip(np.array_split(rng.permutation(n), k), np.array_split(rng.permutation(n) + n, k))]
        res = {}
        for f in range(2):
            test = parts[f] if mode == "train_rest" else np.concatenate([parts[g] for g in range(k) if g != f])
            train = np.setdiff1d(np.arange(len(lab)), test)
            yy = lab.copy()
            yy[test] = -1
            for alpha in alphas:
                sg = ssl.select_sigma(X, yy, seed=seed, alpha=alpha)
                sc = ssl.label_spreading(X, yy, sigma=sg, alpha=alpha)
                tag = "ssl" if alpha == ssl.ALPHA_DEFAULT else f"ssl_alpha_{alpha}"
                res.setdefault(f"{tag}_test", []).append(K.auc(*K.roc_curve(sc[test], lab[test])))
                res.setdefault(f"{tag}_all_pairs", []).append(K.auc(*K.roc_curve(sc, lab)))
                fa, ta = K.roc_curve(sc, lab)
                res.setdefault(f"{tag}_all_pairs_tpr_at_0.02", []).append(float(np.interp(0.02, fa, ta)))
            if svm:
                st, C, g = K.svm_scores(X[train], lab[train], X[test], seed=seed)
                sa = SVC(kernel="rbf", C=C, gamma=g).fit(X[train], lab[train]).decision_function(X)
                res.setdefault("svm_test", []).append(K.auc(*K.roc_curve(st, lab[test])))
                res.setdefault("svm_all_pairs", []).append(K.auc(*K.roc_curve(sa, lab)))
        out[setting] = {m: round(float(np.mean(v)), 4) for m, v in res.items()}
    return out


ALPHAS = (0.1, 0.5, 0.8, 0.85, 0.9, 0.93, 0.95, 0.97, 0.99)
FPRS = (0.02, 0.05, 0.09, 0.2, 0.5)


def alpha_scan(Fw, Fb, lab, seed):
    """See the module docstring (alpha_scan)."""
    from sklearn.svm import SVC
    n = len(lab) // 2

    def area(sc, l):
        return K.auc(*K.roc_curve(sc, l))

    def tprs(sc):
        fa, ta = K.roc_curve(sc, lab)
        return {f"{x:g}": round(float(np.interp(x, fa, ta)), 4) for x in FPRS}

    def rounds(parts, k, mode):
        for f in range(k):
            test = parts[f] if mode == "train_rest" else np.concatenate([parts[g] for g in range(k) if g != f])
            yield test, np.setdiff1d(np.arange(len(lab)), test)

    def summary(per_round, tests):
        avg = np.mean(per_round, axis=0)
        return {"test": round(float(np.mean([area(s[t], lab[t]) for s, t in zip(per_round, tests)])), 4),
                "all_pairs_each_round": round(float(np.mean([area(s, lab) for s in per_round])), 4),
                "all_pairs_averaged_over_rounds": round(area(avg, lab), 4),
                "all_pairs_averaged_over_rounds_tpr": tprs(avg)}

    out = {"alphas": list(ALPHAS)}
    Xw = K.scale_features(Fw)
    feats = {"ssl": Xw, "ssl_binary": K.scale_features(Fb)}
    rng = np.random.default_rng(seed + 2000)
    for setting, (k, mode) in SIZES.items():
        parts = [np.r_[a, b] for a, b in zip(np.array_split(rng.permutation(n), k), np.array_split(rng.permutation(n) + n, k))]
        res = {}
        for net in ("ssl", "ssl_binary"):
            if net == "ssl_binary" and setting != "unlabelled50":
                continue
            for alpha in ALPHAS:
                per, tests = [], []
                for test, _ in rounds(parts, k, mode):
                    yy = lab.copy()
                    yy[test] = -1
                    X = feats[net]
                    per.append(ssl.label_spreading(X, yy, sigma=ssl.select_sigma(X, yy, seed=seed, alpha=alpha), alpha=alpha))
                    tests.append(test)
                res[f"{net}_alpha_{alpha:g}"] = summary(per, tests)
        per, tests = [], []
        for test, train in rounds(parts, k, mode):
            _, C, g = K.svm_scores(Xw[train], lab[train], Xw[test], seed=seed)
            per.append(SVC(kernel="rbf", C=C, gamma=g).fit(Xw[train], lab[train]).decision_function(Xw))
            tests.append(test)
        res["svm"] = summary(per, tests)
        out[setting] = res
    # the best alpha and sigma on the test labels, on the split of the other 50% tests
    parts = split50(lab, seed)
    base = ssl.median_sigma(Xw)
    best = []
    for f in range(2):
        yy = lab.copy()
        yy[parts[f]] = -1
        best.append(max((area(ssl.label_spreading(Xw, yy, sigma=base * fac, alpha=a)[parts[f]], lab[parts[f]]), a, fac)
                        for a in ALPHAS for fac in (0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0)))
    out["oracle_alpha_sigma_unlabelled50"] = {"auc": round(float(np.mean([b[0] for b in best])), 4),
                                              "alpha_per_fold": [b[1] for b in best], "sigma_factor_per_fold": [b[2] for b in best]}
    return out


def split50(lab, seed):
    rng = np.random.default_rng(seed + 1000)
    n = len(lab) // 2
    return [np.r_[a, b] for a, b in zip(np.array_split(rng.permutation(n), 2), np.array_split(rng.permutation(n) + n, 2))]


def network_features(n, E, w, pairs, weighted=True):
    g = N.make_graph(n, E, w if weighted else None)
    props = N.node_properties(g, weighted)
    return N.pair_features(g, props, pairs, weighted)


def _setup(inputs, features):
    ind = Path(inputs)
    d = np.load(features)
    y = d["y"]
    rng = np.random.default_rng(0)
    pos = rng.choice(np.where(y == 1)[0], 1500, replace=False)
    neg = rng.choice(np.where(y == 0)[0], 1500, replace=False)
    idx = np.r_[pos, neg]
    return ind, d, y, idx, y[idx].astype(int), d["pairs"][idx]


def variant(args):
    name, inputs, features = args
    ind, d, y, idx, lab, pairs = _setup(inputs, features)
    X = np.load(ind / "expression.npy")
    n = X.shape[0]
    cpx = np.loadtxt(ind / "complex_edges.tsv", dtype=np.int64, ndmin=2)
    E = np.unique(np.sort(np.vstack([np.loadtxt(ind / "ppi_edges.tsv", dtype=np.int64, ndmin=2), cpx]), axis=1), axis=0)
    w = d["edge_weights"]
    if name == "baseline":
        return name, evaluate(d["X_weighted"][idx], lab, 0)
    if name == "random_negatives":
        nodes = np.unique(E)
        sgi = {tuple(sorted(map(int, p))) for p in d["pairs"][y == 1]}
        r2 = np.random.default_rng(7)
        rp = []
        while len(rp) < 1500:
            a, b = r2.choice(nodes, 2, replace=False)
            if tuple(sorted((int(a), int(b)))) not in sgi:
                rp.append((int(a), int(b)))
        return name, evaluate(network_features(n, E, w, np.vstack([pairs[:1500], np.array(rp)])), lab, 0)
    if name == "ppi_all":
        Ea = np.unique(np.sort(np.vstack([np.loadtxt(ind / "ppi_edges_all.tsv", dtype=np.int64, ndmin=2), cpx]), axis=1), axis=0)
        wa = fgn.edge_weights(X, d["clusters"], Ea)
        return name, evaluate(network_features(n, Ea, wa, pairs), lab, 0)
    if name == "inverse_weights":
        return name, evaluate(network_features(n, E, 1.0 / w, pairs), lab, 0)
    if name == "no_log":
        return name, evaluate(d["X_weighted"][idx], lab, 0, scale=False)
    if name == "median_sigma":
        return name, evaluate(d["X_weighted"][idx], lab, 0, sigma_mode="median")
    if name == "alpha_0.5":
        return name, evaluate(d["X_weighted"][idx], lab, 0, alpha=0.5)
    if name == "genetic_other_settings":
        import genetic
        genes, Xe, Ee, added = genetic.extend(list(d["genes"]), X, E, ind, "genetic_other")
        lab_ = fgn.dcca(Xe)
        we = fgn.edge_weights(Xe, lab_, Ee)
        Fw = network_features(len(genes), Ee, we, pairs)
        Fb = network_features(len(genes), Ee, we, pairs, weighted=False)
        F4 = np.column_stack([Fw[:, 0], Fw[:, 8], Fw[:, 17], Fb[:, 16]])
        return name, {"median_sigma": evaluate(Fw, lab, 0, sigma_mode="median"),
                      "alpha_0.5": evaluate(Fw, lab, 0, alpha=0.5),
                      "four_features": evaluate(F4, lab, 0)}
    if name.startswith("genetic_"):
        import genetic
        genes, Xe, Ee, added = genetic.extend(list(d["genes"]), X, E, ind, name)
        lab_ = fgn.dcca(Xe)
        we = fgn.edge_weights(Xe, lab_, Ee)
        F = network_features(len(genes), Ee, we, pairs)
        out = evaluate(F, lab, 0)
        out["edges"] = int(len(Ee))
        out["genes"] = int(len(np.unique(Ee)))
        out["sample_sgi_pairs_that_are_edges"] = int(sum(frozenset((genes[a], genes[b])) in added for a, b in pairs[lab == 1]))
        out["sample_nonsgi_pairs_that_are_edges"] = int(sum(frozenset((genes[a], genes[b])) in added for a, b in pairs[lab == 0]))
        return name, out
    if name == "four_features_methods":
        Fw, Fb = d["X_weighted"][idx], d["X_binary"][idx]
        return name, evaluate(np.column_stack([Fw[:, 0], Fw[:, 8], Fw[:, 17], Fb[:, 16]]), lab, 0)
    if name == "svm_grid_libsvm_guide":
        grid = {"C": [2.0 ** k for k in range(-5, 16, 2)], "gamma": [2.0 ** k for k in range(-15, 4, 2)]}
        old, K.SVM_GRID = K.SVM_GRID, grid
        try:
            out = evaluate(d["X_weighted"][idx], lab, 0)
        finally:
            K.SVM_GRID = old
        return name, {"svm": out["svm"], "grid": "C 2^-5..2^15, gamma 2^-15..2^3, steps of 2^2"}
    if name == "oracle_settings":
        from sklearn.svm import SVC
        Xs = K.scale_features(d["X_weighted"][idx])
        parts = split50(lab, 0)
        base = ssl.median_sigma(Xs)
        best = {"ssl": [], "svm": []}
        for f in range(2):
            test, train = parts[f], parts[1 - f]
            yy = lab.copy()
            yy[test] = -1
            best["ssl"].append(max(K.auc(*K.roc_curve(ssl.label_spreading(Xs, yy, sigma=base * fac)[test], lab[test]))
                                   for fac in (0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0)))
            best["svm"].append(max(K.auc(*K.roc_curve(SVC(kernel="rbf", C=C, gamma=g).fit(Xs[train], lab[train])
                                                       .decision_function(Xs[test]), lab[test]))
                                   for C in K.SVM_GRID["C"] for g in K.SVM_GRID["gamma"]))
        return name, {m: {"auc": round(float(np.mean(v)), 4)} for m, v in best.items()}
    if name == "convergence":
        from sklearn.svm import SVC
        Xs = K.scale_features(d["X_weighted"][idx])
        parts = split50(lab, 0)
        test, train = parts[0], parts[1]
        yy = lab.copy()
        yy[test] = -1
        sg = ssl.select_sigma(Xs, yy, seed=0)
        W = ssl.affinity(Xs, sg)
        dd = W.sum(1)
        dd[dd == 0] = 1.0
        S = W / np.sqrt(dd)[:, None] / np.sqrt(dd)[None, :]
        Y = np.zeros((len(yy), 2))
        Y[yy == 0, 0] = 1.0
        Y[yy == 1, 1] = 1.0
        out, Ft, done = {}, Y.copy(), 0
        for t in (10, 100, 1000, 10000):
            for _ in range(t - done):
                Ft = ssl.ALPHA_DEFAULT * (S @ Ft) + (1 - ssl.ALPHA_DEFAULT) * Y
            done = t
            sc = Ft[:, 1] / np.where(Ft.sum(1) > 0, Ft.sum(1), 1)
            out[f"ssl_{t}_iterations"] = round(K.auc(*K.roc_curve(sc[test], lab[test])), 4)
        out["ssl_closed_form"] = round(K.auc(*K.roc_curve(ssl.label_spreading(Xs, yy, sigma=sg)[test], lab[test])), 4)
        _, C, g = K.svm_scores(Xs[train], lab[train], Xs[test], seed=0)
        for tol in (1e-3, 1e-5):
            sc = SVC(kernel="rbf", C=C, gamma=g, tol=tol).fit(Xs[train], lab[train]).decision_function(Xs[test])
            out[f"svm_tol_{tol:g}"] = round(K.auc(*K.roc_curve(sc, lab[test])), 4)
        return name, out
    if name == "expression_sets":
        cols = (ind / "expression_columns.txt").read_text().split("\n")
        sets = sorted({c.split(":")[0] for c in cols if c})
        out = {}
        for drop in sets:
            keep = np.array([bool(c) and not c.startswith(drop + ":") for c in cols[:X.shape[1]]])
            M = X[:, keep]
            wd = fgn.edge_weights(M, fgn.dcca(M), E)
            r = evaluate(network_features(n, E, wd, pairs), lab, 0)
            out[f"without_{drop}"] = {"conditions": int(keep.sum()), "ssl": r["ssl"], "svm": r["svm"]}
        return name, out
    if name == "gene_identity_sizes":
        genes = np.unique(pairs)
        pos_of = {g: i for i, g in enumerate(genes)}
        G = np.zeros((len(pairs), len(genes)))
        for k, (a, b) in enumerate(pairs):
            G[k, pos_of[a]] = 1
            G[k, pos_of[b]] = 1
        return name, evaluate_sizes(G, lab, 0, scale=False)
    if name == "all_pairs_scored":
        return name, evaluate_sizes(d["X_weighted"][idx], lab, 0, alphas=(ssl.ALPHA_DEFAULT, 0.5))
    if name == "alpha_scan":
        return name, alpha_scan(d["X_weighted"][idx], d["X_binary"][idx], lab, 0)
    if name == "binary_medians":
        import genetic
        import igraph as ig
        genes = list(d["genes"])
        allp, yy = d["pairs"], d["y"]
        a, b = allp[yy == 1, 0], allp[yy == 1, 1]
        Ea = np.unique(np.sort(np.vstack([np.loadtxt(ind / "ppi_edges_all.tsv", dtype=np.int64, ndmin=2), cpx]), axis=1), axis=0)
        nets = {"methods": (n, E), "all_physical_and_complexes": (n, Ea)}
        g2, _, E2, _ = genetic.extend(genes, X, E, ind, "genetic_other")
        nets["genetic_other"] = (len(g2), E2)
        out = {}
        for label, (nn, Ex) in nets.items():
            g = ig.Graph(n=nn, edges=Ex.tolist())
            m = len(np.unique(Ex))
            props = {"degree": np.array(g.degree()) / (m - 1),
                     "closeness": np.nan_to_num(np.array(g.closeness(), dtype=float)),
                     "betweenness": np.array(g.betweenness(directed=False)) / ((m - 1) * (m - 2) / 2.0),
                     "clustering": np.nan_to_num(np.array(g.transitivity_local_undirected(mode="zero"), dtype=float))}
            out[label] = {"genes": int(m), "edges": int(len(Ex))}
            for p, v in props.items():
                out[label][f"avg_{p}"] = float(f"{np.median((v[a] + v[b]) / 2):.4g}")
                out[label][f"diff_{p}"] = float(f"{np.median(np.abs(v[a] - v[b])):.4g}")
        return name, out
    if name == "weight_scale":
        from scipy.stats import ks_2samp
        out = {}
        allp = d["pairs"]
        Xc = X - X.mean(1, keepdims=True)
        ln = np.sqrt((Xc ** 2).sum(1, keepdims=True))
        for label, M in (("as_is", X), ("gene_standardized",
                         (X - X.mean(1, keepdims=True)) / np.where(X.std(1, keepdims=True) == 0, 1, X.std(1, keepdims=True))),
                         ("unit_length", Xc / np.where(ln == 0, 1, ln))):
            lab_ = fgn.dcca(M)
            ww = fgn.edge_weights(M, lab_, E)
            st = np.zeros(n)
            np.add.at(st, E[:, 0], ww)
            np.add.at(st, E[:, 1], ww)
            dd = np.abs(st[allp[:, 0]] - st[allp[:, 1]])
            av = (st[allp[:, 0]] + st[allp[:, 1]]) / 2
            out[label] = {"median_weight": round(float(np.median(ww)), 3),
                          "sgi_degree_avg_median": round(float(np.median(av[y == 1])), 1),
                          "sgi_degree_diff_median": round(float(np.median(dd[y == 1])), 1),
                          "sgi_degree_diff_p99": round(float(np.percentile(dd[y == 1], 99)), 1),
                          "ks_D": round(float(ks_2samp(dd[y == 1], dd[y == 0]).statistic), 4)}
        return name, out
    if name == "gene_identity":
        genes = np.unique(pairs)
        pos_of = {g: i for i, g in enumerate(genes)}
        G = np.zeros((len(pairs), len(genes)))
        for k, (a, b) in enumerate(pairs):
            G[k, pos_of[a]] = 1
            G[k, pos_of[b]] = 1
        out = evaluate(G, lab, 0, scale=False)
        # how much of a test pair the training pairs already show: the share of test pairs whose two
        # genes both occur in training pairs, for the 2-fold split evaluate() uses
        rng = np.random.default_rng(1000)
        m = len(lab) // 2
        parts = [np.r_[a, b] for a, b in zip(np.array_split(rng.permutation(m), 2), np.array_split(rng.permutation(m) + m, 2))]
        seen = set(pairs[parts[1]].ravel().tolist())
        test = pairs[parts[0]]
        out["test_pairs_with_both_genes_in_training"] = round(float(np.mean([a in seen and b in seen for a, b in test])), 4)
        out["test_pairs_with_one_gene_in_training"] = round(float(np.mean([(a in seen) or (b in seen) for a, b in test])), 4)
        return name, out
    raise KeyError(name)


VARIANTS = ("baseline", "random_negatives", "ppi_all", "inverse_weights", "no_log", "median_sigma",
            "alpha_0.5", "gene_identity", "genetic_other", "genetic_other_no_tong_pairs", "genetic_all", "genetic_other_settings",
            "weight_scale", "four_features_methods", "svm_grid_libsvm_guide", "oracle_settings", "convergence",
            "expression_sets", "gene_identity_sizes", "all_pairs_scored", "binary_medians", "alpha_scan")
NEW = VARIANTS[VARIANTS.index("weight_scale"):]


def main(inputs: str, features: str, out: str, jobs: str = "4", only: str = "") -> None:
    from concurrent.futures import ProcessPoolExecutor
    names = [v for v in VARIANTS if not only or v in only.split(",")]
    with ProcessPoolExecutor(int(jobs)) as ex:
        res = dict(ex.map(variant, [(v, inputs, features) for v in names]))
    if only:
        Path(out).write_text(json.dumps({k: res[k] for k in names}, indent=1) + "\n")
        return
    for k in VARIANTS:
        print(k, res[k], flush=True)
    Path(out).write_text(json.dumps({k: res[k] for k in VARIANTS}, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:6])
