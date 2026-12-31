"""Cross validation on chemically non-redundant drug sets (Table 1, row 2, and Fig. S1).

usage: nonredundant.py DATA OUT.json [--repeats 10]

For each interaction type, each Tanimoto cutoff (0.5, 0.6, 0.7, 0.8) and each repeat: start from the drugs
with a known interaction of the type, remove similar drugs (take the most similar pair, drop one of the two
at random, until no pair reaches the cutoff), keep the interactions among the remaining drugs, and run one
10-fold cross validation, with all seven measures and without the ligand measure.
"""
import argparse

import numpy as np
from indi_ddi import assign_folds, auc, cv_scores, known_pairs, nonredundant_drugs, pair_features, sample_negatives

from common import KEYS, columns, dump, load, r6, rng_for

ap = argparse.ArgumentParser()
ap.add_argument("data")
ap.add_argument("out")
ap.add_argument("--repeats", type=int, default=10)
args = ap.parse_args()
sims, known = load(args.data)
chem = sims[KEYS.index("chemical")]
no_ligand = columns([k for k in KEYS if k != "ligand"])
CUTOFFS = [0.5, 0.6, 0.7, 0.8]


def stats(v):
    v = np.asarray(v, dtype=float)
    return {"mean": r6(v.mean()), "sd": r6(v.std(ddof=1)), "sem": r6(v.std(ddof=1) / np.sqrt(len(v))),
            "min": r6(v.min()), "max": r6(v.max()), "runs": [r6(x) for x in v]}


out = {"repeats": args.repeats, "cutoffs": CUTOFFS, "kinds": {}}
for kind, k in known.items():
    start = np.flatnonzero(k.any(axis=0))
    out["kinds"][kind] = {}
    for cut in CUTOFFS:
        rec = {"drugs_kept": [], "drugs_with_interactions": [], "positives": [], "auc": [], "auc_without_ligand": []}
        for rep in range(args.repeats):
            rng = rng_for("nonredundant", kind, int(cut * 10), rep)
            kept = nonredundant_drugs(chem, start, cut, rng)
            sub = [s[np.ix_(kept, kept)] for s in sims]
            ks = k[np.ix_(kept, kept)]
            pos = known_pairs(ks)
            universe = np.flatnonzero(ks.any(axis=0))
            neg = sample_negatives(ks, len(pos), rng, drugs=universe)
            pairs = np.concatenate([pos, neg])
            y = np.concatenate([np.ones(len(pos), dtype=int), np.zeros(len(neg), dtype=int)])
            fold = assign_folds(y, 10, rng)
            x = pair_features(sub, ks, pairs)
            rec["drugs_kept"].append(len(kept))
            rec["drugs_with_interactions"].append(len(universe))
            rec["positives"].append(len(pos))
            rec["auc"].append(auc(cv_scores(x, y, fold), y))
            rec["auc_without_ligand"].append(auc(cv_scores(x[:, no_ligand], y, fold), y))
        out["kinds"][kind][f"{cut:.1f}"] = {key: stats(v) for key, v in rec.items()}
        e = out["kinds"][kind][f"{cut:.1f}"]
        print(kind, cut, "drugs", e["drugs_kept"]["mean"], e["drugs_with_interactions"]["mean"], "pos", e["positives"]["mean"],
              "auc", e["auc"]["mean"], e["auc"]["sd"], "w/o ligand", e["auc_without_ligand"]["mean"], flush=True)
dump(out, args.out)
