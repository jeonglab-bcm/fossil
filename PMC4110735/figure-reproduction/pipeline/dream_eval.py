"""Table 2 and Fig. 4: GeCON, ARACNE, CLR and MRNET on the 13 datasets of Table 1.

GeCON comes from the gecon package; ARACNE, CLR and MRNET from minet (minet_run.R). Every method is scored
by gecon.score_network on undirected pairs: AUPR and AUROC of the ranked scores, and the largest F0.5
over thresholds. GeCON's ranked score is its total support Pos_support + Neg_support; the F0.5 of its
thresholded network (theta) is reported too.

Variants of the GeCON run are recorded beside it as hypothesis tests, never as the result: tau 15 and 25,
Eq. (7) as printed, no series split, pairs ranked by the larger of the two supports (Eq. 10 read alone), log2 inputs, standardised genes (mean 0, sd 1, which removes the
45/135-degree saturation of Eq. 5), and the steady-state knockouts of the same networks (D*_ko.tsv), on
which all four methods are run again.

Usage: dream_eval.py DATADIR OUT.json [--rscript Rscript]
"""
import json, os, subprocess, sys, tempfile
import numpy as np
import gecon

TAU, THETA = 20.0, 0.5
TAUS = [15.0, 20.0, 25.0]
THETAS = [0.3, 0.4, 0.5, 0.6, 0.7]


def read(datadir, ds):
    names, _, X = gecon.read_matrix(os.path.join(datadir, f"{ds}.tsv"))
    G = np.loadtxt(os.path.join(datadir, f"{ds}_gold.tsv"), dtype=int, ndmin=2)
    return names, X, G


def minet_scores(path, rscript):
    with tempfile.TemporaryDirectory() as tmp:
        pre = os.path.join(tmp, "net")
        subprocess.run([rscript, os.path.join(os.path.dirname(os.path.abspath(__file__)), "minet_run.R"), path, pre],
                       check=True, capture_output=True, text=True)
        out = {}
        for m in ("aracne", "clr", "mrnet"):
            _, _, M = gecon.read_matrix(pre + f"_{m}.tsv")
            out[m] = M
        return out


def r(x):
    return float(round(x, 6))


def main():
    datadir, out = sys.argv[1], sys.argv[2]
    rscript = sys.argv[sys.argv.index("--rscript") + 1] if "--rscript" in sys.argv else "Rscript"
    meta = json.load(open(os.path.join(datadir, "datasets.json")))
    res = {"settings": {"tau": TAU, "theta": THETA, "score": "undirected pairs; AUPR and AUROC trapezoidal; F0.5 maximum over thresholds",
                        "minet": "minet(estimator='spearman', disc='none')"}, "datasets": {}}
    for ds in meta:
        names, X, G = read(datadir, ds)
        seg = meta[ds]["segments"]
        A, sup = gecon.gecon(X, theta=THETA, tau=TAU, segments=seg)
        row = {"gecon": {k: r(v) for k, v in gecon.score_network(G, sup.total, binary=A).items() if k not in ("n_true", "n_pairs")}}
        y_true = gecon.score_network(G, sup.total)
        row["n_true"], row["n_pairs"] = y_true["n_true"], y_true["n_pairs"]
        row["gecon"]["edges"] = int(np.triu(A != 0, 1).sum())
        # binary adjacency scored as a ranking (one threshold)
        b = gecon.score_network(G, np.abs(A).astype(float))
        row["gecon_binary"] = {k: r(b[k]) for k in ("aupr", "auroc", "f_max")}
        # variants: tau grid (ranked scores), theta grid (thresholded F0.5), printed Eq. 7, no segments
        row["variants"] = {}
        for t in TAUS:
            s = gecon.supports(X, tau=t, segments=seg)
            sc = gecon.score_network(G, s.total)
            row["variants"][f"tau={t:g}"] = {"aupr": r(sc["aupr"]), "auroc": r(sc["auroc"]), "f_max": r(sc["f_max"]),
                                             "f_theta": {f"{th:g}": r(gecon.score_network(G, s.total, binary=gecon.network(s, th))["f_binary"]) for th in THETAS}}
        s = gecon.supports(X, tau=TAU, segments=seg, neg_rule="printed")
        sc = gecon.score_network(G, s.total)
        row["variants"]["eq7_printed"] = {k: r(sc[k]) for k in ("aupr", "auroc", "f_max")}
        s = gecon.supports(X, tau=TAU)
        sc = gecon.score_network(G, s.total)
        row["variants"]["no_segments"] = {k: r(sc[k]) for k in ("aupr", "auroc", "f_max")}
        # Eq. (10) read alone: a pair is connected by one support, not by the sum of Definition 3. The gene lists the
        # paper prints for GDS3702 and the labels of Fig. 6a fit that reading (enrichment.py: paper_rule), so it is
        # scored here too: pairs ranked by the larger support, with the angle test and without it (tau above 180).
        for name, t in (("larger_support", TAU), ("larger_support_no_angle_test", 181.0)):
            s = gecon.supports(X, tau=t, segments=seg)
            sc = gecon.score_network(G, np.maximum(s.pos, s.neg))
            row["variants"][name] = {k: r(sc[k]) for k in ("aupr", "auroc", "f_max")}
        # log2 inputs ("the logarithm of the relative abundance", Terminologies used), at smaller tau too
        L = np.log2(np.maximum(X, 1e-6))
        for t in (5.0, 10.0, 20.0):
            s = gecon.supports(L, tau=t, segments=seg)
            sc = gecon.score_network(G, s.total)
            row["variants"][f"log2 tau={t:g}"] = {k: r(sc[k]) for k in ("aupr", "auroc", "f_max")}
            row["variants"][f"log2 tau={t:g}"]["edges_theta_0.5"] = int(np.triu(gecon.network(s, THETA) != 0, 1).sum())
        # standardised genes: each profile to mean 0 and sd 1 before Eq. (5), so the angles are no longer near 45/135
        Zs = (X - X.mean(1, keepdims=True)) / np.where(X.std(1, keepdims=True) == 0, 1, X.std(1, keepdims=True))
        s = gecon.supports(Zs, tau=TAU, segments=seg)
        sc = gecon.score_network(G, s.total)
        row["variants"]["standardised"] = {k: r(sc[k]) for k in ("aupr", "auroc", "f_max")}
        row["variants"]["standardised"]["edges_theta_0.5"] = int(np.triu(gecon.network(s, THETA) != 0, 1).sum())
        # steady-state knockouts of the same network: all four methods again
        kpath = os.path.join(datadir, f"{ds}_ko.tsv")
        _, _, K = gecon.read_matrix(kpath)
        ko = {"conditions": int(K.shape[1])}
        for t in TAUS:
            Ak, sk = gecon.gecon(K, theta=THETA, tau=t)
            sc = gecon.score_network(G, sk.total)
            ko["gecon" if t == TAU else f"gecon tau={t:g}"] = {**{k: r(sc[k]) for k in ("aupr", "auroc", "f_max")}, "edges": int(np.triu(Ak != 0, 1).sum())}
        for m, Mk in minet_scores(kpath, rscript).items():
            sc = gecon.score_network(G, Mk)
            ko[m] = {k: r(sc[k]) for k in ("aupr", "auroc", "f_max")}
        row["knockouts"] = ko
        # random-score control: expected AUPR is the share of true pairs
        row["random_aupr"] = r(row["n_true"] / row["n_pairs"])
        ms = minet_scores(os.path.join(datadir, f"{ds}.tsv"), rscript)
        for m, M in ms.items():
            sc = gecon.score_network(G, M)
            row[m] = {k: r(sc[k]) for k in ("aupr", "auroc", "f_max")}
            # directed scoring: every ordered pair (i, j), i != j, the score symmetric, the gold standard directed
            off = ~np.eye(len(names), dtype=bool)
            yd = (G != 0)[off].astype(int)
            sd = np.maximum(M, M.T)[off]
            row[m]["directed"] = {"aupr": r(gecon.aupr(yd, sd)), "auroc": r(gecon.auroc(yd, sd))}
        off = ~np.eye(len(names), dtype=bool)
        row["gecon"]["directed"] = {"aupr": r(gecon.aupr((G != 0)[off].astype(int), sup.total[off])), "auroc": r(gecon.auroc((G != 0)[off].astype(int), sup.total[off]))}
        row["random_aupr_directed"] = r(float((G != 0)[off].mean()))
        res["datasets"][ds] = row
        print(ds, {m: (row[m]["aupr"], row[m]["auroc"], row[m]["f_max"]) for m in ("gecon", "aracne", "clr", "mrnet")}, flush=True)
    # summaries of the variants over the 13 datasets (means, and on how many datasets GeCON beats all three minet methods)
    D, names = res["datasets"], list(res["datasets"])
    best3 = lambda d, k, src: max(src(d)[m][k] for m in ("aracne", "clr", "mrnet"))
    summ = {"main": {}, "chance_aupr": r(float(np.mean([D[d]["random_aupr"] for d in names])))}
    for k in ("aupr", "auroc", "f_max"):
        summ["main"][k] = {"mean": {m: r(float(np.mean([D[d][m][k] for d in names]))) for m in ("gecon", "aracne", "clr", "mrnet")},
                           "gecon_best_on": int(sum(D[d]["gecon"][k] > best3(d, k, lambda x: D[x]) for d in names))}
    for v in D[names[0]]["variants"]:
        summ[v] = {k: {"mean": r(float(np.mean([D[d]["variants"][v][k] for d in names]))),
                       "gecon_best_on": int(sum(D[d]["variants"][v][k] > best3(d, k, lambda x: D[x]) for d in names))} for k in ("aupr", "auroc", "f_max")}
    summ["knockouts"] = {k: {"mean": {m: r(float(np.mean([D[d]["knockouts"][m][k] for d in names]))) for m in ("gecon", "gecon tau=15", "gecon tau=25", "aracne", "clr", "mrnet")},
                             "gecon_best_on": int(sum(D[d]["knockouts"]["gecon"][k] > best3(d, k, lambda x: D[x]["knockouts"]) for d in names)),
                             "gecon_best_datasets": [d for d in names if D[d]["knockouts"]["gecon"][k] > best3(d, k, lambda x: D[x]["knockouts"])]}
                         for k in ("aupr", "auroc", "f_max")}
    res["summary"] = summ
    json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
