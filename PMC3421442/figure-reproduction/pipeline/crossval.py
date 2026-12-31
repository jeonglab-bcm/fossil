"""Every cross validation of the reproduction that uses the full drug set.

usage: crossval.py DATA FEATURES OUT.json [--runs 10]

For each interaction type (CRD, NCRD) and each run: the positives are the known interactions, the negatives
an equally sized random set of pairs that are not known interactions of that type, and a 10-fold cross
validation gives one pooled AUC. The paper averages 10 such runs and prints mean and standard deviation.

Negative universes (the paper does not say which the cross validation used; see the README):
  own_type   pairs of drugs with a known interaction of the same type (352 or 671 drugs, the "# Drugs"
             of Table 1)  -- the primary run
  known_ddi  pairs of drugs with a known CRD or NCRD (735 drugs)
  all        pairs of all 807 drugs
The measure subsets (Tables S1 and S4), the naive predictor (Figs S6 and S7), the ROC curves and the
double-size negative set are computed on the primary run's draws.
"""
import argparse

import numpy as np
from indi_ddi import assign_folds, auc, best_f1, cv_scores, known_pairs, naive_scores, roc_curve, sample_negatives

from common import KEYS, M, all_pairs, columns, dump, load, r6, rng_for

ap = argparse.ArgumentParser()
ap.add_argument("data")
ap.add_argument("features")
ap.add_argument("out")
ap.add_argument("--runs", type=int, default=10)
args = ap.parse_args()

sims, known = load(args.data)
n = sims[0].shape[0]
index = -np.ones((n, n), dtype=int)
ap_ = all_pairs(n)
index[ap_[:, 0], ap_[:, 1]] = np.arange(len(ap_))
any_known = known["CRD"] | known["NCRD"]
PRIMARY = "own_type"
UNIVERSES = {
    "own_type": lambda kind: np.flatnonzero(known[kind].any(axis=0)),
    "known_ddi": lambda kind: np.flatnonzero(any_known.any(axis=0)),
    "all": lambda kind: np.arange(n),
}
FPR_POINTS = [0.05, 0.1, 0.2, 0.4, 0.6, 0.8]
SUBSETS = {"all_measures": KEYS}
for k in KEYS:
    SUBSETS[f"only_{k}"] = [k]
    SUBSETS[f"without_{k}"] = [x for x in KEYS if x != k]
SUBSETS["without_targets"] = ["chemical", "ligand", "side_effect", "atc"]
GRID = np.linspace(0, 1, 501)


def stats(v):
    v = np.asarray(v, dtype=float)
    return {"mean": r6(v.mean()), "sd": r6(v.std(ddof=1)), "min": r6(v.min()), "max": r6(v.max()), "runs": [r6(x) for x in v]}


def on_grid(scores, labels, grid=GRID):
    fpr, tpr, _ = roc_curve(scores, labels)
    return [r6(x) for x in np.interp(grid, fpr, tpr)]


out = {"runs": args.runs, "folds": 10, "primary": PRIMARY, "roc_grid_points": len(GRID), "fpr_points": FPR_POINTS, "kinds": {}}
for kind, k in known.items():
    feats = np.load(f"{args.features}/features_{kind}.npy", mmap_mode="r")
    pos = known_pairs(k)
    res = {"positives": len(pos), "drugs": int(k.any(axis=0).sum()), "universes": {}, "subsets": {}, "naive": {}}
    for uname, ufun in UNIVERSES.items():
        drugs = ufun(kind)
        rec = {"drugs": len(drugs), "auc": [], "auc_fold_mean": [], "recall": [], "precision": [], "f1": [], "cutoff": []}
        for run in range(args.runs):
            rng = rng_for("cv", kind, uname, run)
            neg = sample_negatives(k, len(pos), rng, drugs=drugs)
            pairs = np.concatenate([pos, neg])
            y = np.concatenate([np.ones(len(pos), dtype=int), np.zeros(len(neg), dtype=int)])
            fold = assign_folds(y, 10, rng)
            x = np.asarray(feats[index[pairs[:, 0], pairs[:, 1]]])
            s = cv_scores(x, y, fold)
            b = best_f1(s, y)
            rec["auc"].append(auc(s, y))
            rec["auc_fold_mean"].append(np.mean([auc(s[fold == f], y[fold == f]) for f in range(10)]))
            for key in ("recall", "precision", "f1", "cutoff"):
                rec[key].append(b[key])
            if uname != PRIMARY:
                # Sensitivity only: three measure subsets under the other negative universes.
                for sname in ("only_chemical", "without_atc", "without_targets"):
                    rec.setdefault("subsets", {}).setdefault(sname, []).append(auc(cv_scores(x[:, columns(SUBSETS[sname])], y, fold), y))
                for i, key in enumerate(KEYS):
                    rec.setdefault("naive", {}).setdefault(key, []).append(auc(naive_scores(sims[i], pairs), y))
                continue
            # The primary universe: the measure subsets, the naive predictor and the ROC curves, on the same draws.
            if run == 0:
                res["roc_indi"] = on_grid(s, y)
            res.setdefault("tpr_at_indi", []).append(on_grid(s, y, FPR_POINTS))
            for sname, keep in SUBSETS.items():
                if sname == "all_measures":
                    res["subsets"].setdefault(sname, []).append(auc(s, y))
                else:
                    res["subsets"].setdefault(sname, []).append(auc(cv_scores(x[:, columns(keep)], y, fold), y))
            for i, key in enumerate(KEYS):
                ns = naive_scores(sims[i], pairs)
                res["naive"].setdefault(key, []).append(auc(ns, y))
                if run == 0:
                    res.setdefault("roc_naive", {})[key] = on_grid(ns, y)
                res.setdefault("tpr_at_naive", {}).setdefault(key, []).append(on_grid(ns, y, FPR_POINTS))
            # A negative set twice the size of the positive set (the paper: "a negligible effect").
            rng2 = rng_for("cv2", kind, run)
            neg2 = sample_negatives(k, 2 * len(pos), rng2, drugs=drugs)
            p2 = np.concatenate([pos, neg2])
            y2 = np.concatenate([np.ones(len(pos), dtype=int), np.zeros(len(neg2), dtype=int)])
            s2 = cv_scores(np.asarray(feats[index[p2[:, 0], p2[:, 1]]]), y2, assign_folds(y2, 10, rng2))
            res.setdefault("double_negatives", []).append(auc(s2, y2))
        res["universes"][uname] = {"drugs": rec["drugs"], **{key: stats(rec[key]) for key in rec if key not in ("drugs", "subsets", "naive")}}
        for extra in ("subsets", "naive"):
            if extra in rec:
                res["universes"][uname][extra] = {sname: stats(v) for sname, v in rec[extra].items()}
        print(kind, uname, res["universes"][uname]["auc"]["mean"], res["universes"][uname]["auc"]["sd"], flush=True)
    res["subsets"] = {sname: stats(v) for sname, v in res["subsets"].items()}
    res["naive"] = {key: stats(v) for key, v in res["naive"].items()}
    res["double_negatives"] = stats(res["double_negatives"])
    out["kinds"][kind] = res
dump(out, args.out)
