"""Do the two interaction matrices of the supplement line up with its similarity matrices?

usage: alignment.py DATA OUT.json [--relabellings 10] [--overlap-draws 200]

A test of the data, not of the paper's method. Each statistic is computed on a matrix as given and again
after the matrix's drugs are relabelled at random (rows and columns permuted together, the similarity
matrices left alone). A matrix whose drugs are in the order of the similarity matrices loses its signal
when relabelled; a matrix that is not in that order does not change.

  cross_validation   AUC of one 10-fold cross validation (negatives among the drugs with an interaction of
                     the type), and the seven naive AUCs against all such negatives
  all_drugs          the same cross validation with the negatives drawn among all 807 drugs, as given and
                     relabelled (5 relabellings)
  degree_score       AUC of a score that uses no similarity at all: the product of the two drugs' numbers of
                     known interactions of the type, against every pair without one among the type's drugs
  profile            Spearman correlation, over drug pairs, between the Jaccard similarity of the two drugs'
                     interaction partners and each similarity measure
  overlap            pairs that are in both matrices. The paper's classes are disjoint (a CRD shares a CYP,
                     an NCRD shares none), so matrices in one drug order share no pair
  degree             Spearman correlation between a drug's number of CRDs and its number of NCRDs
  drugs_in_both      drugs that have a CRD and an NCRD
  shifts             the fewest pairs in both matrices over every cyclic shift of the CRD matrix's drug order,
                     forward and reversed: a simple offset between the two orders would bring it to 0
"""
import argparse

import numpy as np
from indi_ddi import auc, cross_validate, known_pairs
from scipy import stats as st

from common import KEYS, dump, load, r6, rng_for

ap = argparse.ArgumentParser()
ap.add_argument("data")
ap.add_argument("out")
ap.add_argument("--relabellings", type=int, default=20)
ap.add_argument("--overlap-draws", type=int, default=200)
args = ap.parse_args()
sims, known = load(args.data)
n = known["CRD"].shape[0]


def summary(v):
    v = np.asarray(v, dtype=float)
    return {"mean": r6(v.mean()), "sd": r6(v.std(ddof=1)), "min": r6(v.min()), "max": r6(v.max()), "runs": [r6(x) for x in v]}


def against(given, null):
    """The value as given, the relabelled values, and how many of their standard deviations lie between."""
    s = summary(null)
    return {"as_given": r6(given), "relabelled": s, "z": r6((given - s["mean"]) / s["sd"]) if s["sd"] > 0 else None}


def cv_auc(k, rng):
    return cross_validate(sims, k, rng)["auc"]


def cv_auc_all(k, rng):
    return cross_validate(sims, k, rng, drugs=np.arange(n))["auc"]


def degree_score(k):
    drugs = np.flatnonzero(k.any(axis=0))
    a, b = np.triu_indices(len(drugs), 1)
    a, b = drugs[a], drugs[b]
    deg = k.sum(axis=0)
    return auc((deg[a] * deg[b]).astype(float), k[a, b].astype(int))


def naive(k):
    drugs = np.flatnonzero(k.any(axis=0))
    a, b = np.triu_indices(len(drugs), 1)
    a, b = drugs[a], drugs[b]
    y = k[a, b].astype(int)
    return [auc(s[a, b], y) for s in sims]


def profile(k):
    drugs = np.flatnonzero(k.any(axis=0))
    m = k[np.ix_(drugs, drugs)].astype(float)
    inter = m @ m.T
    deg = m.sum(axis=1)
    union = deg[:, None] + deg[None, :] - inter
    jac = np.where(union > 0, inter / np.where(union > 0, union, 1), 0.0)
    a, b = np.triu_indices(len(drugs), 1)
    return [float(st.spearmanr(jac[a, b], s[np.ix_(drugs, drugs)][a, b])[0]) for s in sims]


def relabel(k, rng):
    p = rng.permutation(n)
    return k[np.ix_(p, p)]


out = {"relabellings": args.relabellings, "overlap_draws": args.overlap_draws, "kinds": {}}
for kind, k in known.items():
    given = {"auc": cv_auc(k, rng_for("alignment", kind, "given")), "naive": naive(k), "profile": profile(k)}
    null = {"auc": [], "naive": [], "profile": []}
    for i in range(args.relabellings):
        rng = rng_for("alignment", kind, i)
        kr = relabel(k, rng)
        null["auc"].append(cv_auc(kr, rng))
        null["naive"].append(naive(kr))
        null["profile"].append(profile(kr))
    out["kinds"][kind] = {
        "cross_validation": against(given["auc"], null["auc"]),
        "naive": {key: against(given["naive"][j], [v[j] for v in null["naive"]]) for j, key in enumerate(KEYS)},
        "profile": {key: against(given["profile"][j], [v[j] for v in null["profile"]]) for j, key in enumerate(KEYS)},
    }
    wide = [cv_auc_all(relabel(k, rng_for("alignment", kind, "all", i)), rng_for("alignment", kind, "all-cv", i)) for i in range(5)]
    out["kinds"][kind]["all_drugs"] = against(cv_auc_all(k, rng_for("alignment", kind, "all", "given")), wide)
    out["kinds"][kind]["degree_score"] = r6(degree_score(k))
    e = out["kinds"][kind]["cross_validation"]
    print(kind, "AUC as given", e["as_given"], "relabelled", e["relabelled"]["mean"], e["relabelled"]["sd"], flush=True)

c, m = known["CRD"], known["NCRD"]
both = int(np.triu(c & m, 1).sum())
deg = float(st.spearmanr(c.sum(axis=0), m.sum(axis=0))[0])
drugs_both = int((c.any(axis=0) & m.any(axis=0)).sum())
null_both, null_deg, null_drugs = [], [], []
for i in range(args.overlap_draws):
    cr = relabel(c, rng_for("alignment", "overlap", i))
    null_both.append(int(np.triu(cr & m, 1).sum()))
    null_deg.append(float(st.spearmanr(cr.sum(axis=0), m.sum(axis=0))[0]))
    null_drugs.append(int((cr.any(axis=0) & m.any(axis=0)).sum()))
out["overlap"] = against(both, null_both)
out["degree"] = against(deg, null_deg)
out["drugs_in_both"] = against(drugs_both, null_drugs)
fewest = None
for reverse in (False, True):
    for shift in range(n):
        p = (np.arange(n) + shift) % n
        if reverse:
            p = p[::-1]
        v = int(np.triu(c[np.ix_(p, p)] & m, 1).sum())
        if fewest is None or v < fewest["pairs_in_both"]:
            fewest = {"pairs_in_both": v, "shift": shift, "reversed": reverse}
out["shifts"] = {"orders_tried": 2 * n, "fewest": fewest}
print("pairs in both", both, "relabelled", out["overlap"]["relabelled"]["mean"], out["overlap"]["relabelled"]["sd"],
      "degree correlation", r6(deg), flush=True)
dump(out, args.out)
