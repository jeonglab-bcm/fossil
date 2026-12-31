"""The prediction step: score every pair that is not a known interaction, cut at the best-F1 cutoff of the
cross validation, and count.

usage: predict.py DATA FEATURES CROSSVAL.json OUT.json [--seeds 5]

Per interaction type and seed: train on all known interactions and an equally sized negative set drawn among
the drugs with a known interaction of the type, score the remaining pairs, and train again on a second
negative set to score the first (Materials and methods, "Novel predictions"). A pair is predicted when its
score reaches the mean best-F1 cutoff of the 10 cross-validation runs.
"""
import argparse

import numpy as np
from indi_ddi import score_all_pairs
from scipy import stats as st

from common import dump, load, r6, rng_for

ap = argparse.ArgumentParser()
ap.add_argument("data")
ap.add_argument("features")
ap.add_argument("crossval")
ap.add_argument("out")
ap.add_argument("--seeds", type=int, default=5)
ap.add_argument("--universe", default="own_type")
args = ap.parse_args()
import json

cv = json.load(open(args.crossval))
sims, known = load(args.data)
n = sims[0].shape[0]
any_known = known["CRD"] | known["NCRD"]
novel_drug = ~any_known.any(axis=0)  # no CRD and no NCRD in the supplement (PCRDs are not in it)


def stats(v):
    v = np.asarray(v, dtype=float)
    return {"mean": r6(v.mean()), "sd": r6(v.std(ddof=1)), "min": r6(v.min()), "max": r6(v.max()), "runs": [r6(x) for x in v]}


PAPER_CUTOFF = {"CRD": 0.426, "NCRD": 0.477}  # the lowest score in the paper's Table S2 (sensitivity only)


def run(kind, universe, seeds):
    k = known[kind]
    other = known["NCRD" if kind == "CRD" else "CRD"]
    feats = np.load(f"{args.features}/features_{kind}.npy", mmap_mode="r")
    cutoff = cv["kinds"][kind]["universes"][universe]["cutoff"]["mean"]
    drugs = {"own_type": np.flatnonzero(k.any(axis=0)), "known_ddi": np.flatnonzero(any_known.any(axis=0)), "all": np.arange(n)}[universe]
    keys = ("predicted", "predicted_other_type", "share_other_type", "log10_p_other_type", "predicted_not_other_type",
            "involving_novel_drugs", "spearman_known_predicted", "pearson_known_predicted", "spearman_all_drugs",
            "predicted_at_paper_cutoff", "share_other_type_at_paper_cutoff", "involving_novel_drugs_at_paper_cutoff")
    rec = {key: [] for key in keys}
    for seed in range(seeds):
        r = score_all_pairs(sims, k, rng_for("predict", kind, universe, seed), negative_drugs=drugs, features=feats)
        pairs, called = r["pairs"], r["scores"] >= cutoff
        is_other = other[pairs[:, 0], pairs[:, 1]]
        involves_novel = novel_drug[pairs[:, 0]] | novel_drug[pairs[:, 1]]
        npred, nboth = int(called.sum()), int((called & is_other).sum())
        # Hypergeometric test: known interactions of the other type among the predicted pairs.
        logp = st.hypergeom.logsf(nboth - 1, len(pairs), int(is_other.sum()), npred) / np.log(10)
        novel = called & ~is_other
        pred_deg = np.bincount(pairs[novel].ravel(), minlength=n)
        known_deg = k.sum(axis=0)
        has = known_deg > 0
        at_paper = r["scores"] >= PAPER_CUTOFF[kind]
        rec["predicted"].append(npred)
        rec["predicted_other_type"].append(nboth)
        rec["share_other_type"].append(100 * nboth / npred)
        rec["log10_p_other_type"].append(logp)
        rec["predicted_not_other_type"].append(int(novel.sum()))
        rec["involving_novel_drugs"].append(int((called & involves_novel).sum()))
        rec["spearman_known_predicted"].append(st.spearmanr(known_deg[has], pred_deg[has])[0])
        rec["pearson_known_predicted"].append(st.pearsonr(known_deg[has], pred_deg[has])[0])
        rec["spearman_all_drugs"].append(st.spearmanr(known_deg, pred_deg)[0])
        rec["predicted_at_paper_cutoff"].append(int(at_paper.sum()))
        rec["share_other_type_at_paper_cutoff"].append(100 * int((at_paper & is_other).sum()) / max(1, int(at_paper.sum())))
        rec["involving_novel_drugs_at_paper_cutoff"].append(int((at_paper & involves_novel).sum()))
    return {"cutoff": cutoff, "pairs_scored": len(pairs), "known_other_type_among_scored": int(is_other.sum()),
            **{key: stats(v) for key, v in rec.items()}}


out = {"seeds": args.seeds, "universe": args.universe, "drugs_without_known_ddi": int(novel_drug.sum()),
       "paper_cutoff": PAPER_CUTOFF, "kinds": {}}
for kind in known:
    e = run(kind, args.universe, args.seeds)
    # Sensitivity: the other negative universes, two seeds each.
    e["other_universes"] = {u: run(kind, u, 2) for u in ("known_ddi", "all") if u != args.universe}
    out["kinds"][kind] = e
    print(kind, "cutoff", e["cutoff"], {key: v["mean"] for key, v in e.items() if isinstance(v, dict) and "mean" in v}, flush=True)
dump(out, args.out)
