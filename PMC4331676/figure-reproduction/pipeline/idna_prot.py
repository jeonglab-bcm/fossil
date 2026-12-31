"""iDNA-Prot (Lin, Fang, Xiao and Chou 2011, PLoS One 6:e24756; ref. 16 of the paper), rebuilt.

Usage: idna_prot.py PSSMS.npz FILTER.tsv OUTDIR [--jobs N]

The paper compares SVM-PSSM-DT with an in-house iDNA-Prot (Table 3, Figs 4 and 5) and gives no
setting of it. This is iDNA-Prot as Lin et al. define it, from the sequence alone:

* each residue becomes the number of Lin et al.'s Table 1, 1 / (1 + exp(-x)) of the amino acid's
  factor score for molecular volume (the printed three decimals are used); residues outside the
  20 (X) are skipped;
* the grey model GM(2,1) is fitted to that series x0(1..n) by least squares (their Eqs. 2 to 9):
  x1 is the running sum of x0, z1(k) = (x1(k) + x1(k-1)) / 2, and
  x0(k) - x0(k-1) + a1 x0(k) + a2 z1(k) = b for k = 2..n;
* the 23 features are the 20 amino-acid frequencies and |a1|, |a2|, |b| (their Eq. 11);
* a random forest of 560 trees with 5 features tried at each split (the footnote of their
  Table 2), seed 0. The score of a sequence is the share of the forest voting "binds DNA", and it
  is called DNA-binding above one half.

Written to OUTDIR: idna_prot.json (jackknife on the 1,075 benchmark sequences; PDB186 from the
forest trained on the benchmark after the homology filter of the main run; and, as a test of the
homology filter and not as a result of ours, PDB186 from the forest trained on the whole
benchmark, with the number of PDB186 chains whose sequence is also in the benchmark) and
idna_prot_decisions.json (the scores behind the ROC curves of Figs 4 and 5). Two more tests of
the gap to the paper's row: our specificity at the vote threshold that gives the paper's
sensitivity (83.81), and the out-of-bag accuracy of the forest for seeds 0 to 4 (how much the
forest's own randomness moves the accuracy). A third: the AUC of our jackknife when the score
takes few values, the hard call alone (two values) or the vote share rounded to tenths, because the
paper's AUC (76.10) is close to what the single point of its SN and SP gives (74.27). The sequences come
from the PSSM archive, which carries them; no PSSM is used.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from joblib import Parallel, delayed
from sklearn.ensemble import RandomForestClassifier

import pssmdt

from experiments import load, rounded, subset

# Lin et al. 2011, Table 1, second column: the logistic of the factor score for molecular volume
CODE = {"A": 0.325, "C": 0.297, "D": 0.025, "E": 0.814, "F": 0.869, "G": 0.791, "H": 0.158, "I": 0.849,
        "K": 0.630, "L": 0.182, "M": 0.902, "N": 0.720, "P": 0.164, "Q": 0.047, "R": 0.818, "S": 0.008,
        "T": 0.901, "V": 0.367, "W": 0.662, "Y": 0.957}
AA = "ACDEFGHIKLMNPQRSTVWY"
TREES, MTRY, SEED = 560, 5, 0


def gm21(x0: np.ndarray) -> np.ndarray:
    """Least-squares a1, a2 and b of the grey model GM(2,1) for the series x0."""
    x1 = np.cumsum(x0)
    z1 = 0.5 * (x1[1:] + x1[:-1])
    B = np.column_stack([-x0[1:], -z1, np.ones(len(x0) - 1)])
    U = x0[1:] - x0[:-1]
    return np.linalg.lstsq(B, U, rcond=None)[0]


def encode(sequence: str) -> np.ndarray:
    seq = [c for c in sequence.upper() if c in CODE]
    comp = np.array([seq.count(a) for a in AA], dtype=float) / len(seq)
    # Six significant digits: the least-squares solver's last bits differ between CPUs, and the
    # forest (which reads its input as 32-bit floats) must not. Without this one tree in 560 changed
    # its vote for one sequence when the 11th decimal moved.
    grey = [float(f"{v:.6g}") for v in np.abs(gm21(np.array([CODE[c] for c in seq])))]
    return np.concatenate([comp, grey])


def forest():
    return RandomForestClassifier(n_estimators=TREES, max_features=MTRY, random_state=SEED, n_jobs=1)


def _loo(X, y, i):
    tr = np.delete(np.arange(len(y)), i)
    return float(forest().fit(X[tr], y[tr]).predict_proba(X[i:i + 1])[0, 1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pssms"); ap.add_argument("filter"); ap.add_argument("outdir")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    D = load(a.pssms)
    out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
    idx, te = subset(D, "benchmark"), subset(D, "pdb186")
    X = np.array([encode(str(D["sequence"][i])) for i in idx])
    y = D["label"][idx]
    score = np.array(Parallel(n_jobs=a.jobs, batch_size=8)(delayed(_loo)(X, y, i) for i in range(len(y))))
    removed = {line.split("\t")[0] for line in Path(a.filter).read_text().splitlines()[1:] if line.strip()}
    keep = [k for k, i in enumerate(idx) if str(D["id"][i]) not in removed]
    Xte, yte = np.array([encode(str(D["sequence"][i])) for i in te]), D["label"][te]
    s186 = forest().fit(X[keep], y[keep]).predict_proba(Xte)[:, 1]
    leak = forest().fit(X, y).predict_proba(Xte)[:, 1]
    bench_seqs = {str(D["sequence"][i]) for i in idx}
    # the vote threshold at which our jackknife sensitivity is the paper's 83.81 (440 of 525)
    cut = np.sort(score[y == 1])[::-1][439]
    at_sn = pssmdt.metrics(y, score - cut + 1e-9, threshold=0.0)
    oob = [round(100 * float(RandomForestClassifier(n_estimators=TREES, max_features=MTRY, random_state=sd, oob_score=True,
                                                    n_jobs=1).fit(X, y).oob_score_), 4) for sd in range(5)]
    res = {"method": "iDNA-Prot as in Lin et al. 2011: 20 amino-acid frequencies and |a1|, |a2|, |b| of GM(2,1)",
           "trees": TREES, "features_per_split": MTRY, "seed": SEED, "dimension": int(X.shape[1]),
           "jackknife": rounded(pssmdt.metrics(y, score, threshold=0.5)),
           "jackknife_at_paper_SN": {"vote_threshold": round(float(cut), 6), **rounded(at_sn)},
           "jackknife_AUC_with_few_score_values": {
               "hard_call": round(pssmdt.metrics(y, (score > 0.5).astype(float), threshold=0.5)["AUC"], 4),
               "vote_share_rounded_to_tenths": round(pssmdt.metrics(y, np.round(score, 1), threshold=0.5)["AUC"], 4),
               "single_point_of_the_paper": round((83.81 + 64.73) / 2, 2)},
           "out_of_bag_ACC_seeds_0_to_4": oob,
           "pdb186": {"training": len(keep), **rounded(pssmdt.metrics(yte, s186, threshold=0.5))},
           "pdb186_no_filter": {"training": len(y), **rounded(pssmdt.metrics(yte, leak, threshold=0.5)),
                                "pdb186_sequences_also_in_benchmark": sum(str(D["sequence"][i]) in bench_seqs for i in te)}}
    (out / "idna_prot.json").write_text(json.dumps(res, indent=1) + "\n")
    (out / "idna_prot_decisions.json").write_text(json.dumps(
        {"benchmark": {"id": [str(D["id"][i]) for i in idx], "label": y.tolist(),
                       "iDNA-Prot": [round(float(v), 6) for v in score]},
         "pdb186": {"id": [str(D["id"][i]) for i in te], "label": yte.tolist(),
                    "iDNA-Prot": [round(float(v), 6) for v in s186]}}) + "\n")
    print(res, flush=True)


if __name__ == "__main__":
    main()
