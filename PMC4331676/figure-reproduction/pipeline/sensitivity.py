"""Sensitivity of the PSSM-DT jackknife (Tables 1 and 2) to the settings the paper does not state.

Usage: sensitivity.py PSSMS.npz PSSM_DIR BLASTP.tsv OUT.json [--jobs N]

Each variant changes one input of the main run (UniRef100 2014_01 PSSMs, raw scores, all 1,075
sequences, features scaled to [-1, 1], C and gamma from a 5-fold grid with split seed 0) and reruns
the grid search and the jackknife:

* uniref90: PSSMs from UniRef90 2014_01 instead (PSSM_DIR/pssm_uniref90_2014_01.npz);
* logistic: the PSSM passed through 1 / (1 + exp(-x)) before the transformation;
* no_defects: without the 7 DNA strands and the 5 X-containing chains of the supplement;
* split_seed_1: C and gamma chosen on another 5-fold split;
* unscaled: the transformation fed to the SVM without scaling;
* logistic_wide_grid, unscaled_wide_grid: the same two with the grid extended to log2 C = -5..21
  and log2 gamma = 3..-25, because on LIBSVM's default grid both end at its smallest gamma.

For Table 4 the PSSM-DT model is trained, with the main run's C and gamma, on the benchmark after
removing chains whose identity to a same-class PDB186 chain (cd-hit-2d's definition, from the
blastp alignments) exceeds 25 (the main run), 30, 40 (cd-hit's lowest threshold), 50, 60, 70, 80,
90 or 99 %, or nothing at all.

pdb186_parameters asks what C and gamma could do for Table 4: for the UniRef100 and the UniRef90
PSSMs, with the 25 % filter and with no filter, the model is trained at every point of LIBSVM's
default grid and scored on PDB186 itself. The best accuracy and AUC found that way are tuned on
the test set, so they are an upper bound, not a result; each entry also gives the range over the
grid and the true positive rate of our curve at the paper's false positive rate (27.17 %, where
the paper has 87.09 %).

For Fig. 2, the rank among the 400 pairs of (R,R), (R,P), (P,R) and (A,R) is computed from the
discriminant weights of the full-benchmark model with scaled or unscaled features in Eq. 12, with
either sign taken as "DNA-binding", for the raw and the logistic PSSM, and from the plain
difference of the class means of the features.

For Fig. 1 the LG sweep (5-fold cross validation, split seed 0, a grid search per LG) is repeated
with the UniRef90 PSSMs.

For Table 2 the four comparator encodings are rerun (grid search and jackknife) on the UniRef90
PSSMs, and on the raw scores instead of the logistic ones. They are also run without a grid search:
with LIBSVM's default parameters (C = 1, gamma = 1 / dimension) on the scaled and on the unscaled
features, and with the C and gamma that the grid search chose for PSSM-DT. For Table 4 the PDB186 test is also
repeated with the UniRef90 PSSMs, with and without the 25 % filter.

For Table 1 the two halves, PSSM-DDT and PSSM-SDT, are rerun (each with its own grid search and
jackknife) under the variants of PSSM-DT: UniRef90 profiles, the logistic PSSM, without the 12
defective chains, another split for C and gamma, and unscaled features (table1_halves). The paper's
conclusion that PSSM-DT is above both halves is then tested in the main run and with UniRef90.

occurrence_probabilities reads the paper's "occurrence probability of amino acid j at position i"
literally. PSI-BLAST's score is ln(q / p) / lambda, rounded, with q the probability it estimates
for the amino acid at the position, p the background frequency and lambda = 0.3176 (BLOSUM62,
ungapped), so exp(lambda * score) is q up to a factor per amino acid, which the scaling of each
feature to [-1, 1] removes. PSSM-DT is computed on that and everything rerun: grid search and
jackknife (and the two halves), the PDB186 test with the 25 % filter and without, and the ranks
of Fig. 2's four pairs.

fig2_references holds the readings of Eq. 12 that the papers it cites allow (ref. 50, Liu et al.
2012, which takes the equation from Lingner and Meinicke 2008): the rows of M at unit length (the
Gist package ref. 50 used normalises its kernel that way); all descriptor weights squared, not
only the positive ones (ref. 50 ranks by absolute weight); the model trained on the unscaled
features (ref. 50 scales nothing); and a linear kernel, for which W = A M is the discriminant
itself (as in Lingner and Meinicke), with C chosen by 5-fold cross validation.

comparators_as_cited builds the two DNAbinder encodings as Kumar et al. 2007 (ref. 21) define
them, not as Lou et al. 2014 do: PSSM-21 is the sum of each column of the PSSM (a sum over the
sequence, not a mean; today's PSSM has no column for X, so 20 values), on the raw scores and on
the scores scaled to 0..1 by (value - minimum) / (maximum - minimum) within the PSSM; PSSM-400 is,
for each residue type, the sum of the rows of that min-max PSSM at the positions where the
sequence has it. Each is run with its own grid search and jackknife, on features scaled to
[-1, 1] and unscaled. ACC (Dong et al. 2009, ref. 76) is rerun with LG = 2 and LG = 10 on the
logistic and on the raw scores; the paper does not give the LG of its ACC.

These are hypothesis tests for the causes in results.json; none of them is the reproduction.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pssmdt

from joblib import Parallel, delayed

from experiments import features, grid, jackknife, load, rounded, subset
from pssmdt.svm import LOG2C, LOG2G

WIDE_C = tuple(range(-5, 22, 2))
WIDE_G = tuple(range(3, -26, -2))
PAPER_FPR_186 = 100 - 72.83  # Table 4: SP 72.83, SN 87.09

LAMBDA = 0.3176  # BLOSUM62, ungapped: a PSI-BLAST score is ln(q / p) / LAMBDA, rounded

DEFECTS = {"1AOII", "3THWD", "4FCYC", "4GNXL", "4GNXK", "4JJNJ", "4JJNI",
           "1XMZA", "2C15A", "2V5IA", "2QM0A", "2Y0GA"}


def run(X, y, jobs, seed=0, scale=True, wide=False):
    Xs = pssmdt.scale(X) if scale else X
    g, _ = grid(Xs, y, jobs, seed, *((WIDE_C, WIDE_G) if wide else ()))
    dec = jackknife(Xs, y, 2.0 ** g["log2C"], 2.0 ** g["log2gamma"], jobs)
    res = {"log2C": g["log2C"], "log2gamma": g["log2gamma"], "jackknife": rounded(pssmdt.metrics(y, dec))}
    if wide:
        res["grid"] = {"log2C": [WIDE_C[0], WIDE_C[-1]], "log2gamma": [WIDE_G[0], WIDE_G[-1]],
                       "cv_accuracy": round(g["cv_accuracy"], 6)}
    return res


def fixed(X, y, jobs, log2c, gamma):
    """Jackknife at given parameters, no grid search."""
    return rounded(pssmdt.metrics(y, jackknife(X, y, 2.0 ** log2c, gamma, jobs)))


def _test_point(X, y, Xte, yte, c, g):
    dec = pssmdt.PSSMDTClassifier(2.0 ** c, 2.0 ** g).fit(X, y).decision_function(Xte)
    m = pssmdt.metrics(yte, dec)
    f, t = pssmdt.roc_curve_points(yte, dec)
    return c, g, m, float(np.interp(PAPER_FPR_186, f, t))


def pdb186_parameters(D, X, y, idx, blastp, chosen, jobs):
    """PDB186 metrics at every C and gamma of the default grid, with and without the 25 % filter."""
    label = {str(D["id"][i]): int(D["label"][i]) for i in range(len(D["id"])) if D["set"][i] == "benchmark"}
    plabel = {str(D["id"][i]): int(D["label"][i]) for i in range(len(D["id"])) if D["set"][i] == "pdb186"}
    best = {}
    for line in Path(blastp).read_text().splitlines():
        q, s_, nident, length, qlen, slen, ev = line.split("\t")
        q, s_ = q.split("|")[0], s_.split("|")[0]
        if label[q] == plabel[s_]:
            best[q] = max(best.get(q, 0.0), int(nident) / min(int(qlen), int(slen)))
    te = subset(D, "pdb186")
    Xte, yte = features(D, te, "PSSM-DT"), D["label"][te]
    ids = [str(D["id"][i]) for i in idx]
    out = {}
    for name, keep in (("filter_25", [k for k, pid in enumerate(ids) if best.get(pid, 0.0) <= 0.25]),
                       ("no_filter", list(range(len(ids))))):
        pts = Parallel(n_jobs=jobs)(delayed(_test_point)(X[keep], y[keep], Xte, yte, c, g) for c in LOG2C for g in LOG2G)
        entry = lambda p: {"log2C": p[0], "log2gamma": p[1], **rounded(p[2]), "TPR_at_paper_FPR": round(p[3], 2)}
        at = [p for p in pts if (p[0], p[1]) == (chosen["log2C"], chosen["log2gamma"])][0]
        out[name] = {"training": len(keep),
                     "at_cross_validated_parameters": entry(at),
                     "best_ACC_tuned_on_test": entry(max(pts, key=lambda p: p[2]["ACC"])),
                     "best_AUC_tuned_on_test": entry(max(pts, key=lambda p: p[2]["AUC"])),
                     "closest_AUC_to_paper_87.40": entry(min(pts, key=lambda p: abs(p[2]["AUC"] - 87.40))),
                     "ACC_range": [round(min(p[2]["ACC"] for p in pts), 2), round(max(p[2]["ACC"] for p in pts), 2)],
                     "AUC_range": [round(min(p[2]["AUC"] for p in pts), 2), round(max(p[2]["AUC"] for p in pts), 2)]}
        print("pdb186_parameters", name, out[name], flush=True)
    return out


def filters(D, X, y, idx, blastp, main_run):
    """PDB186 metrics after removing benchmark chains above each identity threshold."""
    label = {str(D["id"][i]): int(D["label"][i]) for i in range(len(D["id"])) if D["set"][i] == "benchmark"}
    plabel = {str(D["id"][i]): int(D["label"][i]) for i in range(len(D["id"])) if D["set"][i] == "pdb186"}
    best = {}
    for line in Path(blastp).read_text().splitlines():
        q, s_, nident, length, qlen, slen, ev = line.split("\t")
        q, s_ = q.split("|")[0], s_.split("|")[0]
        if label[q] != plabel[s_]:
            continue
        best[q] = max(best.get(q, 0.0), int(nident) / min(int(qlen), int(slen)))
    te = subset(D, "pdb186")
    Xte, yte = features(D, te, "PSSM-DT"), D["label"][te]
    ids = [str(D["id"][i]) for i in idx]
    out = []
    for t in (0.25, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 0.99, None):
        keep = [k for k, pid in enumerate(ids) if t is None or best.get(pid, 0.0) <= t]
        clf = pssmdt.PSSMDTClassifier(2.0 ** main_run["log2C"], 2.0 ** main_run["log2gamma"]).fit(X[keep], y[keep])
        m = rounded(pssmdt.metrics(yte, clf.decision_function(Xte)))
        out.append({"max_identity": t, "training": len(keep), "removed": len(ids) - len(keep), "pdb186": m})
        print("filter", t, len(ids) - len(keep), m, flush=True)
    return out


PAIRS = ("RR", "RP", "PR", "AR")


def raw_encoding(pssm, seq, e):
    """A comparator encoding on the raw scores: undo the logistic by passing logit-free values."""
    orig = pssmdt.core.logistic
    try:
        pssmdt.core.logistic = lambda x: np.asarray(x, dtype=np.float64)
        return pssmdt.encode(pssm, seq, e, 5)
    finally:
        pssmdt.core.logistic = orig


def ranks(W, positive_only=True):
    """Rank (1 = largest) of the four pairs by the root sum of squares of their positive descriptor
    weights (of all their descriptor weights with positive_only=False), the four pairs on top, and
    how many of the 20 descriptor weights of the four pairs (panel B of Fig. 2) are positive."""
    aa = pssmdt.AMINO_ACIDS
    w = np.asarray(W).reshape(5, 20, 20)
    P = (pssmdt.pair_weights(W, 5) if positive_only else np.sqrt((w ** 2).sum(0))).ravel()
    order = list(np.argsort(-P, kind="stable"))
    return {p: order.index(aa.index(p[0]) * 20 + aa.index(p[1])) + 1 for p in PAIRS} | \
        {"top4": ["".join((aa[k // 20], aa[k % 20])) for k in order[:4]],
         "positive_of_20": int(sum(w[l, aa.index(p[0]), aa.index(p[1])] > 0 for p in PAIRS for l in range(5)))}


def signed_alpha(model):
    """alpha_i * y_i of the support vectors, positive for DNA-binding."""
    return model.dual_coef_.ravel() * (1.0 if model.classes_[1] == 1 else -1.0)


def _linear_cv(K, y, log2c):
    from pssmdt.svm import cv_decision
    return float(np.mean((cv_decision(K, y, 2.0 ** log2c, 5, 0) > 0) == (y > 0)))


def reference_weight_variants(X, y, main_run, unscaled_run, jobs):
    """Eq. 12 as the papers it cites allow it to be read (see the module docstring)."""
    from sklearn.svm import SVC
    from pssmdt.svm import TOL
    clf = pssmdt.PSSMDTClassifier(2.0 ** main_run["log2C"], 2.0 ** main_run["log2gamma"]).fit(X, y)
    A, sv, Xs = signed_alpha(clf.model_), clf.model_.support_, clf.Xs_
    out = {"unit_length_rows": ranks(A @ (Xs / np.linalg.norm(Xs, axis=1, keepdims=True))[sv]),
           "all_weights_not_only_positive": ranks(A @ Xs[sv], positive_only=False)}
    m = SVC(C=2.0 ** unscaled_run["log2C"], kernel="rbf", gamma=2.0 ** unscaled_run["log2gamma"], tol=TOL).fit(X, y)
    out["model_on_unscaled_features"] = {"log2C": unscaled_run["log2C"], "log2gamma": unscaled_run["log2gamma"],
                                         **ranks(signed_alpha(m) @ X[m.support_])}
    K = Xs @ Xs.T
    grid_c = tuple(range(-15, 0, 2))
    accs = Parallel(n_jobs=jobs)(delayed(_linear_cv)(K, y, c) for c in grid_c)
    best = grid_c[int(np.argmax(accs))]  # ties to the smaller C
    lin = SVC(C=2.0 ** best, kernel="linear", tol=TOL).fit(Xs, y)
    out["linear_kernel"] = {"log2C": best, "cv_accuracy": round(max(accs), 6), "log2C_grid": [grid_c[0], grid_c[-1]],
                            **ranks(signed_alpha(lin) @ Xs[lin.support_])}
    return out


def halves(X, y, jobs, seed=0, scale=True):
    """PSSM-DDT and PSSM-SDT cut from PSSM-DT features, each with its own grid search and jackknife."""
    sdt = pssmdt.sdt_mask(5)
    return {"PSSM-DDT": run(X[:, ~sdt], y, jobs, seed, scale), "PSSM-SDT": run(X[:, sdt], y, jobs, seed, scale)}


def probabilities(pssm):
    """exp(LAMBDA * score): PSI-BLAST's probability of each amino acid at each position, up to a
    factor per amino acid (its background frequency)."""
    return np.exp(LAMBDA * np.asarray(pssm, dtype=np.float64))


def pdb186_with(D, X, y, idx, feature, blastp, chosen):
    """PDB186 metrics of a model on the given features, trained with the 25 % filter and without."""
    label = {str(D["id"][i]): int(D["label"][i]) for i in range(len(D["id"])) if D["set"][i] == "benchmark"}
    plabel = {str(D["id"][i]): int(D["label"][i]) for i in range(len(D["id"])) if D["set"][i] == "pdb186"}
    best = {}
    for line in Path(blastp).read_text().splitlines():
        q, s_, nident, length, qlen, slen, ev = line.split("\t")
        q, s_ = q.split("|")[0], s_.split("|")[0]
        if label[q] == plabel[s_]:
            best[q] = max(best.get(q, 0.0), int(nident) / min(int(qlen), int(slen)))
    te = subset(D, "pdb186")
    Xte, yte = np.array([feature(D["pssm"][i]) for i in te]), D["label"][te]
    ids = [str(D["id"][i]) for i in idx]
    out = {}
    for name, keep in (("filter_25", [k for k, pid in enumerate(ids) if best.get(pid, 0.0) <= 0.25]),
                       ("no_filter", list(range(len(ids))))):
        clf = pssmdt.PSSMDTClassifier(2.0 ** chosen["log2C"], 2.0 ** chosen["log2gamma"]).fit(X[keep], y[keep])
        out[name] = {"training": len(keep), **rounded(pssmdt.metrics(yte, clf.decision_function(Xte)))}
    return out


def minmax(pssm):
    s = np.asarray(pssm, dtype=np.float64)
    return (s - s.min()) / (s.max() - s.min())


def kumar_pssm21(pssm, sequence, normalised):
    """Kumar et al. 2007, PSSM-21: the sum of each column of the PSSM (20 values without X)."""
    return (minmax(pssm) if normalised else np.asarray(pssm, dtype=np.float64)).sum(axis=0)


def kumar_pssm400(pssm, sequence):
    """Kumar et al. 2007, PSSM-400: for each residue type, the sum of the rows of the min-max PSSM
    at the positions where the sequence has it (residue-major, 20 x 20)."""
    p = minmax(pssm)
    seq = np.array(list(sequence.upper()))
    return np.concatenate([p[seq == r].sum(axis=0) for r in pssmdt.AMINO_ACIDS])


def acc_lg(pssm, lg_max, logistic):
    """Auto-cross covariance (the package's ACC) with another LG, on the logistic or the raw scores."""
    p = pssmdt.logistic(pssm) if logistic else np.asarray(pssm, dtype=np.float64)
    p = p - p.mean(axis=0)
    n = p.shape[0]
    return np.concatenate([(p[: n - lg].T @ p[lg:]).ravel() / (n - lg) for lg in range(1, lg_max + 1)])


def comparators_as_cited(D, idx, y, jobs):
    seqs = [str(D["sequence"][i]) for i in idx]
    enc = {"PSSM-21, column sums of the raw scores": lambda S, q: kumar_pssm21(S, q, False),
           "PSSM-21, column sums of the min-max PSSM": lambda S, q: kumar_pssm21(S, q, True),
           "PSSM-400, sums by residue type of the min-max PSSM": kumar_pssm400}
    out = {"kumar_2007": {}, "acc_other_lg": {}}
    for name, f in enc.items():
        X = np.array([f(D["pssm"][i], q) for i, q in zip(idx, seqs)])
        out["kumar_2007"][name] = {"scaled": run(X, y, jobs), "unscaled": run(X, y, jobs, scale=False)}
        print(name, out["kumar_2007"][name], flush=True)
    for lg in (2, 10):
        for logistic in (True, False):
            X = np.array([acc_lg(D["pssm"][i], lg, logistic) for i in idx])
            name = f"LG {lg}, {'logistic' if logistic else 'raw'} scores"
            out["acc_other_lg"][name] = run(X, y, jobs)
            print("ACC", name, out["acc_other_lg"][name], flush=True)
    return out


def weight_variants(X, y, run_res):
    clf = pssmdt.PSSMDTClassifier(2.0 ** run_res["log2C"], 2.0 ** run_res["log2gamma"]).fit(X, y)
    A = clf.model_.dual_coef_.ravel()
    sv = clf.model_.support_
    sign = 1.0 if clf.model_.classes_[1] == 1 else -1.0
    out = {}
    for name, M in (("scaled", clf.Xs_), ("unscaled", X)):
        W = sign * (A @ M[sv])
        out[name] = ranks(W)
        out[name + "_other_sign"] = ranks(-W)
    out["class_mean_difference"] = ranks(X[y == 1].mean(0) - X[y == 0].mean(0))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pssms"); ap.add_argument("pssm_dir"); ap.add_argument("blastp"); ap.add_argument("out")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    D = load(a.pssms)
    idx = subset(D, "benchmark")
    y = D["label"][idx]
    X = features(D, idx, "PSSM-DT")
    res = {"main": run(X, y, a.jobs)}
    print("main", res["main"], flush=True)
    D90 = load(Path(a.pssm_dir) / "pssm_uniref90_2014_01.npz")
    i90 = subset(D90, "benchmark")
    assert [str(D90["id"][i]) for i in i90] == [str(D["id"][i]) for i in idx]
    res["uniref90"] = run(features(D90, i90, "PSSM-DT"), D90["label"][i90], a.jobs)
    print("uniref90", res["uniref90"], flush=True)
    Xl = np.array([pssmdt.pssm_dt(pssmdt.logistic(D["pssm"][i]), 5) for i in idx])
    res["logistic"] = run(Xl, y, a.jobs)
    print("logistic", res["logistic"], flush=True)
    keep = [k for k, i in enumerate(idx) if str(D["id"][i]) not in DEFECTS]
    res["no_defects"] = run(X[keep], y[keep], a.jobs)
    res["no_defects"]["n"] = len(keep)
    print("no_defects", res["no_defects"], flush=True)
    res["split_seed_1"] = run(X, y, a.jobs, seed=1)
    print("split_seed_1", res["split_seed_1"], flush=True)
    res["unscaled"] = run(X, y, a.jobs, scale=False)
    print("unscaled", res["unscaled"], flush=True)
    res["logistic_wide_grid"] = run(Xl, y, a.jobs, wide=True)
    print("logistic_wide_grid", res["logistic_wide_grid"], flush=True)
    res["unscaled_wide_grid"] = run(X, y, a.jobs, scale=False, wide=True)
    print("unscaled_wide_grid", res["unscaled_wide_grid"], flush=True)
    res["fig2_weights"] = {"raw_pssm": weight_variants(X, y, res["main"]),
                           "logistic_pssm": weight_variants(Xl, y, res["logistic"])}
    print("fig2", res["fig2_weights"], flush=True)
    res["fig2_references"] = reference_weight_variants(X, y, res["main"], res["unscaled"], a.jobs)
    print("fig2_references", res["fig2_references"], flush=True)
    X90 = features(D90, i90, "PSSM-DT")
    res["table1_halves"] = {"uniref90": halves(X90, D90["label"][i90], a.jobs),
                            "logistic": halves(Xl, y, a.jobs),
                            "no_defects": halves(X[keep], y[keep], a.jobs),
                            "split_seed_1": halves(X, y, a.jobs, seed=1),
                            "unscaled": halves(X, y, a.jobs, scale=False)}
    print("table1_halves", res["table1_halves"], flush=True)
    Xq = np.array([pssmdt.pssm_dt(probabilities(D["pssm"][i]), 5) for i in idx])
    q = run(Xq, y, a.jobs)
    res["occurrence_probabilities"] = {
        "lambda": LAMBDA, **q, "halves": halves(Xq, y, a.jobs),
        "fig2_weights": weight_variants(Xq, y, q)["scaled"],
        "pdb186": pdb186_with(D, Xq, y, idx, lambda S: pssmdt.pssm_dt(probabilities(S), 5), a.blastp, q)}
    print("occurrence_probabilities", res["occurrence_probabilities"], flush=True)
    res["comparators_as_cited"] = comparators_as_cited(D, idx, y, a.jobs)
    res["pdb186_filters"] = filters(D, X, y, idx, a.blastp, res["main"])
    res["pdb186_uniref90"] = filters(D90, features(D90, i90, "PSSM-DT"), D90["label"][i90], i90, a.blastp,
                                     res["uniref90"])
    res["pdb186_uniref90"] = [f for f in res["pdb186_uniref90"] if f["max_identity"] in (0.25, None)]
    res["pdb186_parameters"] = {
        "uniref100": pdb186_parameters(D, X, y, idx, a.blastp, res["main"], a.jobs),
        "uniref90": pdb186_parameters(D90, features(D90, i90, "PSSM-DT"), D90["label"][i90], i90, a.blastp,
                                      res["uniref90"], a.jobs)}
    enc = {}
    for e in ("AvePscore-20", "AvePscore-400", "Pscore-100", "ACC"):
        enc[e] = {"uniref90": run(features(D90, i90, e), D90["label"][i90], a.jobs)["jackknife"]}
        raw = np.array([raw_encoding(D["pssm"][i], str(D["sequence"][i]), e) for i in idx])
        enc[e]["raw_scores"] = run(raw, y, a.jobs)["jackknife"]
        Xe = features(D, idx, e)
        enc[e]["libsvm_defaults"] = fixed(pssmdt.scale(Xe), y, a.jobs, 0, 1.0 / Xe.shape[1])
        enc[e]["libsvm_defaults_unscaled"] = fixed(Xe, y, a.jobs, 0, 1.0 / Xe.shape[1])
        enc[e]["pssmdt_parameters"] = fixed(pssmdt.scale(Xe), y, a.jobs, res["main"]["log2C"], 2.0 ** res["main"]["log2gamma"])
        print(e, enc[e], flush=True)
    res["encodings"] = enc
    lg90 = []
    for lg in range(1, 15):
        Xs = pssmdt.scale(features(D90, i90, "PSSM-DT", lg))
        g, dec = grid(Xs, D90["label"][i90], a.jobs)
        m = pssmdt.metrics(D90["label"][i90], dec)
        lg90.append({"LG": lg, "ACC": round(m["ACC"] / 100, 4), "MCC": round(m["MCC"], 4)})
    res["lg_uniref90"] = {"sweep": lg90, "best_LG_ACC": max(lg90, key=lambda r: r["ACC"])["LG"]}
    print("lg_uniref90", res["lg_uniref90"], flush=True)
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
