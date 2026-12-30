"""One-off: the paper's 64 expression conditions, rebuilt with Eisen et al. 1998's own data file.

    PYTHONPATH=../package/src:pipeline python one_off/eisen_expression.py INPUTS FEATURES.npz Figure2.txt output/searches.json

Figure2.txt is the data file of Eisen et al. 1998 (the paper's reference 31), no longer on its server;
the Wayback Machine holds a copy of 2001-03-06:
  https://web.archive.org/web/20010306113219id_/http://genome-www.stanford.edu:80/clustering/Figure2.txt
  sha256 9e0d8f0c2202b8cf358a1b2b0b79834bafbdc131ff8dee7e15b1e5751af8ce48
It holds 2,467 genes and 79 conditions, among them exactly the counts the Methods give: 6 heat-shock
points, 9 sporulation points (spo 0-11 and spo5 2-11), and 32 cell-cycle points (alpha 0-119 and
Elu 0-390). With Cho 1998's 17 points that is 64.

The test: our pipeline's 17 Cho conditions plus those 47 columns (genes that are not in Eisen's file get
the condition mean, the paper's rule for missing values), then the Fig. 3 setting on the first repeat's
pairs, and the SGI pairs' weighted-degree medians against those read from Additional file 1
(Figs S18 and S20). Not part of the pipeline: web.archive.org rate-limits and is not a stable input.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import hypotheses as H  # noqa: E402
from fgnssl import fgn  # noqa: E402


def main(inputs, features, eisen, out):
    ind = Path(inputs)
    d = np.load(features)
    genes = ind.joinpath("genes.txt").read_text().split()
    X = np.load(ind / "expression.npy")
    cols = ind.joinpath("expression_columns.txt").read_text().split("\n")[:X.shape[1]]
    lines = Path(eisen).read_text(errors="replace").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    head = lines[0].split("\t")
    use = [i for i, h in enumerate(head) if h.split(" ")[0] in ("alpha", "Elu", "heat", "spo", "spo5")]
    rows = {}
    for ln in lines[1:]:
        f = ln.split("\t")
        if len(f) > max(use):
            rows[f[0].strip().upper()] = [float(f[i]) if f[i].strip() else np.nan for i in use]
    Z = np.full((len(genes), len(use)), np.nan)
    for k, g in enumerate(genes):
        if g in rows:
            Z[k] = rows[g]
    found = int((~np.isnan(Z).all(1)).sum())
    Z = np.where(np.isnan(Z), np.nanmean(Z, axis=0, keepdims=True), Z)
    cho = np.array([c.startswith("cho:") for c in cols])
    _, _, y, idx, lab, pairs = H._setup(inputs, features)
    E = np.unique(np.sort(np.vstack([np.loadtxt(ind / "ppi_edges.tsv", dtype=np.int64, ndmin=2),
                                     np.loadtxt(ind / "complex_edges.tsv", dtype=np.int64, ndmin=2)]), axis=1), axis=0)
    allp, yy = d["pairs"], d["y"]
    res = {"eisen_file_genes": len(rows), "network_genes_in_eisen_file": found, "network_genes": len(genes),
           "eisen_columns_used": [head[i] for i in use]}
    for label, M in (("pipeline_54_conditions", X), ("cho_17_plus_eisen_47", np.hstack([X[:, cho], Z])),
                     ("eisen_47_only", Z)):
        w = fgn.edge_weights(M, fgn.dcca(M), E)
        r = H.evaluate(H.network_features(len(genes), E, w, pairs), lab, 0)
        st = np.zeros(len(genes))
        np.add.at(st, E[:, 0], w)
        np.add.at(st, E[:, 1], w)
        av = (st[allp[:, 0]] + st[allp[:, 1]]) / 2
        dd = np.abs(st[allp[:, 0]] - st[allp[:, 1]])
        res[label] = {"conditions": int(M.shape[1]), "ssl": r["ssl"], "svm": r["svm"], "median_weight": round(float(np.median(w)), 3),
                      "sgi_degree_avg_median": round(float(np.median(av[yy == 1])), 1),
                      "sgi_degree_diff_median": round(float(np.median(dd[yy == 1])), 1)}
        print(label, res[label], flush=True)
    rec = json.loads(Path(out).read_text()) if Path(out).exists() else {}
    rec["eisen_expression"] = res
    Path(out).write_text(json.dumps(rec, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:5])
