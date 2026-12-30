"""Table 2: do the paper's GeCON scores follow each network's share of true pairs? (Review on #61.)

At the paper's settings GeCON connects 84% to 100% of all pairs. A network that connects every pair has
recall 1 and precision equal to the share of true pairs p. Scored as a single precision-recall point,
with the curve drawn straight from (0, 1) to that point, its area is (1 + p) / 2, whatever the data.
This step compares the paper's GeCON AUPR and AUROC with:
- (1 + p) / 2, for undirected pairs (p from the gold standard alone; it needs no simulation);
- our thresholded GeCON network scored the same way: (0, 1) -> (R, P) -> (1, p);
- our ranked AUPR (the score in Table 2), for contrast.

It also asks whether any single thresholded network could give the paper's three GeCON scores of a
dataset: every count of true and false positives is tried (one_point), with the area under the ROC curve
of one point, (1 + TPR - FPR) / 2, the F0.5 of that point, and six ways of drawing a precision-recall
curve through one point. A dataset counts when all three printed values come back at printed precision.

Usage: table2_density.py DREAM_DIR PAPER_VALUES.json OUT.json
"""
import json, os, sys
import numpy as np
import gecon
from gecon.evaluate import undirected_truth, upper


def printed_match(expected, observed):
    dec = len(expected.split(".")[1]) if "." in expected else 0
    return abs(float(expected) - observed) <= 0.5 * 10 ** -dec + 1e-12


PR_ONE_POINT = {  # area under a precision-recall curve drawn through one point (R, P); p is the share of true pairs
    "(0,1) to (R,P) to (1,p)": lambda P, R, p: (1 + P) / 2 * R + (P + p) / 2 * (1 - R),
    "(0,1) to (R,P) to (1,0)": lambda P, R, p: (1 + P) / 2 * R + P / 2 * (1 - R),
    "(0,P) to (R,P) to (1,p)": lambda P, R, p: P * R + (P + p) / 2 * (1 - R),
    "(0,1) to (R,P) only": lambda P, R, p: (1 + P) / 2 * R,
    "P x R": lambda P, R, p: P * R,
    "average precision, P R + (1 - R) p": lambda P, R, p: P * R + (1 - R) * p,
}


def one_point(t2, meta, gold):
    """For each dataset and each PR convention: the number of (TP, FP) counts whose three one-point scores all
    equal the paper's printed GeCON AUPR, AUROC and F0.5; on undirected pairs and on directed edges."""
    out = {}
    for mode in ("undirected", "directed"):
        fits = {name: [] for name in PR_ONE_POINT}
        for ds in meta:
            n = gold[ds].shape[0]
            T = int(((gold[ds] + gold[ds].T) > 0).sum() // 2) if mode == "undirected" else int((gold[ds] != 0).sum())
            N = n * (n - 1) // 2 if mode == "undirected" else n * (n - 1)
            p = T / N
            e = [t2[k][ds]["gecon"] for k in ("aupr", "auroc", "f")]
            hit = dict.fromkeys(PR_ONE_POINT, 0)
            for tp in range(T + 1):
                for fp in range(N - T + 1):
                    if tp + fp == 0:
                        continue
                    P, R, fpr = tp / (tp + fp), tp / T, fp / (N - T)
                    f = 0.0 if P + R == 0 else 1.25 * P * R / (0.25 * P + R)
                    if not (printed_match(e[1], (1 + R - fpr) / 2) and printed_match(e[2], f)):
                        continue
                    for name, area in PR_ONE_POINT.items():
                        hit[name] += printed_match(e[0], area(P, R, p))
            for name in PR_ONE_POINT:
                if hit[name]:
                    fits[name].append(ds)
        out[mode] = {"datasets_where_some_network_gives_all_three_printed_scores": fits,
                     "most_datasets_for_one_convention": max(len(v) for v in fits.values())}
    return out


def main():
    ddir, paper, out = sys.argv[1:4]
    meta = json.load(open(os.path.join(ddir, "datasets.json")))
    t2 = json.load(open(paper))["table2"]
    rows, gold = {}, {}
    for ds, m in meta.items():
        _, _, X = gecon.read_matrix(os.path.join(ddir, f"{ds}.tsv"))
        G = np.loadtxt(os.path.join(ddir, f"{ds}_gold.tsv"), dtype=int, ndmin=2)
        gold[ds] = G
        A, s = gecon.gecon(X, segments=m["segments"])
        y = undirected_truth(G)
        pred = upper(np.abs(A)) > 0
        tp = int((y.astype(bool) & pred).sum())
        P = tp / max(int(pred.sum()), 1)
        R = tp / int(y.sum())
        p = float(y.mean())
        rows[ds] = {"share_true": round(p, 6), "all_pairs_line": round((1 + p) / 2, 6),
                    "ours_point_line": round((1 + P) / 2 * R + (P + p) / 2 * (1 - R), 6),
                    "ours_ranked_aupr": round(gecon.aupr(y, upper(s.total)), 6),
                    "precision": round(P, 6), "recall": round(R, 6),
                    "paper_aupr": t2["aupr"][ds]["gecon"], "paper_auroc": t2["auroc"][ds]["gecon"]}
    ds = list(rows)
    res = {"datasets": rows, "comparisons": {}}
    for col in ("paper_aupr", "paper_auroc"):
        paper_v = np.array([float(rows[d][col]) for d in ds])
        for k in ("all_pairs_line", "ours_point_line", "ours_ranked_aupr", "share_true"):
            v = np.array([rows[d][k] for d in ds])
            res["comparisons"][f"{col} vs {k}"] = {
                "r": round(float(np.corrcoef(v, paper_v)[0, 1]), 3),
                "mean_ours": round(float(v.mean()), 3), "mean_paper": round(float(paper_v.mean()), 3),
                "max_abs_diff": round(float(np.abs(v - paper_v).max()), 3),
                "within_printed": int(sum(printed_match(rows[d][col], rows[d][k]) for d in ds)),
                "within_0.05": int(sum(abs(float(rows[d][col]) - rows[d][k]) <= 0.05 for d in ds))}
    res["one_point"] = one_point(t2, meta, gold)
    json.dump(res, open(out, "w"), indent=1)
    print("one point:", {k: v["most_datasets_for_one_convention"] for k, v in res["one_point"].items()})
    for k, v in res["comparisons"].items():
        print(k, v)


if __name__ == "__main__":
    main()
