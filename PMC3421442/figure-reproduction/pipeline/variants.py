"""Hypothesis tests for the results that do not match: the primary cross validation with one thing changed.

usage: variants.py DATA FEATURES OUT.json [--runs 10] [--hide-runs 0]

Each variant reruns the 10-fold cross validation of the primary setting (negatives among the drugs with a known
interaction of the same type) with one change, on `--runs` draws:
  exclude_other_type    negatives are not known interactions of either type (the supplement has no PCRDs)
  symmetric_features    each feature is the larger of its two orientations (28 distinct features)
  long_fit              the logistic regression run to 1,000 iterations and a tolerance of 1e-10
  per_fold_auc          the mean of the ten per-fold AUCs instead of the pooled AUC (in crossval.json)
  hide_test_fold        (--hide-runs N; slow) the features of each fold computed without the test fold's
                        interactions, so that no test pair is matched to another test pair
Sensitivity variants are hypothesis tests. None of them is the reproduction's result.
"""
import argparse

import numpy as np
from indi_ddi import (assign_folds, auc, cross_validate, cv_scores, fit_logistic, known_pairs, predict_logistic,
                      sample_negatives)

from common import M, all_pairs, dump, load, r6, rng_for

ap = argparse.ArgumentParser()
ap.add_argument("data")
ap.add_argument("features")
ap.add_argument("out")
ap.add_argument("--runs", type=int, default=10)
ap.add_argument("--hide-runs", type=int, default=0)
args = ap.parse_args()
sims, known = load(args.data)
n = sims[0].shape[0]
index = -np.ones((n, n), dtype=int)
pairs_all = all_pairs(n)
index[pairs_all[:, 0], pairs_all[:, 1]] = np.arange(len(pairs_all))
any_known = known["CRD"] | known["NCRD"]
swap = [M * j + i for i in range(M) for j in range(M)]


def stats(v):
    v = np.asarray(v, dtype=float)
    return {"mean": r6(v.mean()), "sd": r6(v.std(ddof=1)) if len(v) > 1 else 0.0, "min": r6(v.min()), "max": r6(v.max()),
            "runs": [r6(x) for x in v]}


out = {"runs": args.runs, "hide_runs": args.hide_runs, "kinds": {}}
for kind, k in known.items():
    feats = np.load(f"{args.features}/features_{kind}.npy", mmap_mode="r")
    pos = known_pairs(k)
    drugs = np.flatnonzero(k.any(axis=0))
    rec = {"baseline": [], "exclude_other_type": [], "symmetric_features": [], "long_fit": [], "long_fit_max_score_change": []}
    for run in range(args.runs):
        rng = rng_for("cv", kind, "own_type", run)  # the primary run's draws
        neg = sample_negatives(k, len(pos), rng, drugs=drugs)
        pairs = np.concatenate([pos, neg])
        y = np.concatenate([np.ones(len(pos), dtype=int), np.zeros(len(neg), dtype=int)])
        fold = assign_folds(y, 10, rng)
        x = np.asarray(feats[index[pairs[:, 0], pairs[:, 1]]])
        base = cv_scores(x, y, fold)
        rec["baseline"].append(auc(base, y))
        rec["symmetric_features"].append(auc(cv_scores(np.maximum(x, x[:, swap]), y, fold), y))
        long = np.empty(len(y))
        for f in range(10):
            te = fold == f
            long[te] = predict_logistic(fit_logistic(x[~te], y[~te], max_iter=1000, tol=1e-10), x[te])
        rec["long_fit"].append(auc(long, y))
        rec["long_fit_max_score_change"].append(round(float(np.abs(long - base).max()), 9))
        rng2 = rng_for("variant-exclude", kind, run)
        neg2 = sample_negatives(any_known, len(pos), rng2, drugs=drugs)
        p2 = np.concatenate([pos, neg2])
        rec["exclude_other_type"].append(auc(cv_scores(np.asarray(feats[index[p2[:, 0], p2[:, 1]]]), y, assign_folds(y, 10, rng2)), y))
    res = {key: stats(v) for key, v in rec.items()}
    res["negatives_available_excluding_other_type"] = int(np.triu(~any_known[np.ix_(drugs, drugs)], 1).sum())
    res["known_other_type_among_own_drugs"] = int(np.triu((any_known & ~k)[np.ix_(drugs, drugs)], 1).sum())
    res["pairs_among_own_drugs"] = int(len(drugs) * (len(drugs) - 1) // 2)
    if args.hide_runs:
        hidden, shown = [], []
        for run in range(args.hide_runs):
            hidden.append(cross_validate(sims, k, rng_for("hide", kind, run), hide_test_fold=True)["auc"])
            shown.append(cross_validate(sims, k, rng_for("hide", kind, run), hide_test_fold=False)["auc"])
        res["hide_test_fold"] = stats(hidden)
        res["hide_test_fold_same_draws_not_hidden"] = stats(shown)
    out["kinds"][kind] = res
    print(kind, {key: (v["mean"] if isinstance(v, dict) else v) for key, v in res.items()}, flush=True)
dump(out, args.out)
