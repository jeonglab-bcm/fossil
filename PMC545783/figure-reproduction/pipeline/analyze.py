"""Run the paper's analyses of the isoprenoid data with the package ggm3.

usage: analyze.py S1.txt S2.txt BOOTSTRAP.json OUT.json [--seed 7] [--random 100]

Writes everything the figures, the table and the text claims need: the pairwise correlations, the
frequentist modified GGM (Figures 3 and 4a), the latent random graph before and after attaching
the 795 candidate genes (Figures 4b and 4c), the conventional GGM and its bootstrap (Figures 1
and 2), the pathways that attach (Table 2), and the variants behind the causes in
results_notes.json.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ggm3  # noqa: E402
from data import TABLE1, load_candidates, load_isoprenoid  # noqa: E402

DROP = 0.3     # the paper: "if theta_ij dropped by more than 0.3"
ALPHA = 0.05   # the paper's level in the frequentist approach; assumed for "H0 accepted" too
# Results, "Attaching additional pathway genes to the network", last two paragraphs
LEAVE_RUNS = 10       # random sets of four genes
LEAVE_STANDARD = 4    # of them, also refitted with the conventional model

ATTACH_GENES = {
    "Plastoquinonebiosynthesis": ["DXR", "MCT", "CMK", "GGPPS11", "GGPPS12", "AACT1", "HMGR1", "FPPS1"],
    "Carotenoidbiosynthesis": ["DXPS2", "HDS", "HDR", "GGPPS11", "DPPS2", "PPDS2"],
    "PorphyrinChlorophyllmetabolism": ["DXPS2", "DXPS3", "DXR", "CMK", "MCT", "HDS", "HDR", "GGPPS11", "GGPPS12"],
    "Phytosterolbiosynthesis": ["FPPS1", "HMGS", "DPPS2", "PPDS1", "PPDS2"],
}

TABLE2 = {
    "both": ["Plastoquinonebiosynthesis", "Carotenoidbiosynthesis", "Calvincycle", "Histidinemetabolism",
             "Onecarbonpool", "Tocopherolbiosynthesis", "PorphyrinChlorophyllmetabolism"],
    "MEP": ["Plastoquinonebiosynthesis", "Carotenoidbiosynthesis", "PorphyrinChlorophyllmetabolism",
            "Onecarbonpool", "Calvincycle"],
    "MVA": ["Plastoquinonebiosynthesis", "Phytosterolbiosynthesis"],
}


def r6(a):
    return [None if not np.isfinite(v) else round(float(v), 6) for v in np.asarray(a, float).ravel()]


def attach_table(lists, pairs, pathway_of, cand_path, n_random, seed, share="list"):
    """Table 2. For each set of gene pairs (all, within MEP, within MVA): the share of each
    pathway in the list of well-attaching genes, summed over the pairs, against the same sum for
    random lists of the same sizes. A pathway attaches when its sum is above the 95% point of the
    n_random random sums."""
    paths = sorted(set(cand_path))
    index = {p: k for k, p in enumerate(paths)}
    cp = np.array([index[p] for p in cand_path])
    size = np.bincount(cp, minlength=len(paths))
    m = len(cand_path)
    rng = np.random.default_rng(seed)

    def stat(ls):
        tot = np.zeros(len(paths))
        for l in ls:
            if len(l) == 0:
                continue
            c = np.bincount(cp[l], minlength=len(paths))
            tot += c / len(l) if share == "list" else c / size
        return tot

    out = {}
    for name in ("both", "MEP", "MVA"):
        sel = [k for k, (i, j) in enumerate(pairs)
               if name == "both" or (pathway_of[i] == name and pathway_of[j] == name)]
        ls = [lists[k] for k in sel]
        obs = stat(ls)
        rnd = np.array([stat([rng.choice(m, size=len(l), replace=False) for l in ls])
                        for _ in range(n_random)])
        q95 = np.quantile(rnd, 0.95, axis=0) if len(ls) else np.zeros(len(paths))
        above = (rnd >= obs[None, :]).mean(axis=0) if len(ls) else np.ones(len(paths))
        out[name] = {
            "pairs": len(sel),
            "pathways": {p: {"sum": round(float(obs[k]), 4), "random_mean": round(float(rnd[:, k].mean()), 4),
                             "random_95": round(float(q95[k]), 4), "random_max": round(float(rnd[:, k].max()), 4),
                             "share_random_at_least": round(float(above[k]), 3),
                             "attaches": bool(obs[k] > q95[k]), "above_all_random": bool(obs[k] > rnd[:, k].max())}
                         for k, p in enumerate(paths)},
        }
        out[name]["significant"] = sorted(p for p, v in out[name]["pathways"].items() if v["attaches"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("s1")
    ap.add_argument("s2")
    ap.add_argument("bootstrap")
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--random", type=int, default=100)
    a = ap.parse_args(argv)

    names, agi, pathway, x = load_isoprenoid(a.s1)
    cand_path, cand_probe, cand_agi, c = load_candidates(a.s2)
    n, q = x.shape
    iu = np.triu_indices(q, 1)
    pairs = list(zip(*[v.tolist() for v in iu]))
    ix = {g: k for k, g in enumerate(names)}
    out = {"n": n, "genes": names, "agi": agi, "pathway": pathway, "pairs": [list(p) for p in pairs],
           "candidates": len(cand_path), "candidate_pathways": len(set(cand_path))}

    # --- Table 1 against the supplement ----------------------------------------------------------
    t1 = {name: acc for name, acc, _ in TABLE1}
    out["table1"] = {
        "rows": len(TABLE1),
        "rows_list": [[name, acc] for name, acc, _ in TABLE1],
        "in_supplement": sum(g in ix for g in t1),
        "agi_agree": sum(g in ix and agi[ix[g]].upper() == t1[g].upper() for g in t1),
        "missing": [g for g in t1 if g not in ix],
        "supplement_only": [g for g in names if g not in t1],
    }

    r = ggm3.correlation(x)
    out["correlation"] = r6(r[iu])

    # --- frequentist modified GGM (Figures 3, 4a) --------------------------------------------------
    f = ggm3.frequentist_graph(x, alpha=ALPHA)
    out["frequentist"] = {"p_max": [float(v) for v in f["p_max"][iu]],
                          "p_adjusted": [float(v) for v in f["p_adjusted"][iu]],
                          "edge": [bool(v) for v in f["adjacency"][iu]],
                          "edges": int(f["adjacency"][iu].sum())}
    fa = f["adjacency"]

    # --- latent random graph (Figures 4b, 4c) ------------------------------------------------------
    before = ggm3.latent_graph(x, candidates=c, theta_candidates=0.0)
    after = ggm3.latent_graph(x, candidates=c, theta_candidates=1.0)
    alone = ggm3.latent_graph(x)
    tb, ta = before["theta"][iu], after["theta"][iu]
    out["latent"] = {"theta_before": r6(tb), "theta_after": r6(ta), "theta_model_only": r6(alone["theta"][iu]),
                     "iterations": [before["iterations"], after["iterations"], alone["iterations"]],
                     "converged": [bool(before["converged"]), bool(after["converged"]), bool(alone["converged"])],
                     "none_increases": bool((ta <= tb + 1e-9).all()),
                     "dropped": int(((tb - ta) > DROP).sum())}
    # convergence check: ten times tighter and from other starting values
    alt = [ggm3.latent_graph(x, candidates=c, theta_candidates=0.0, theta0=t0, tol=1e-7)["theta"][iu]
           for t0 in (0.01, 0.5, 1.0)]
    out["latent"]["max_change_other_starts"] = float(max(np.abs(v - tb).max() for v in alt))

    # --- conventional GGM: backward selection under BIC, and its bootstrap (Figures 1, 2) ----------
    s = np.cov(x, rowvar=False)
    sel = ggm3.backward_selection(s, n)
    sa = sel["adjacency"]
    boot = json.load(open(a.bootstrap))
    reps = np.array([[ch == "1" for ch in m] for m in boot["replicates"]])
    prob = reps.mean(axis=0)
    out["standard"] = {"edge": [bool(v) for v in sa[iu]], "edges": int(sa[iu].sum()),
                       "bootstrap": r6(prob), "boot": int(boot["boot"]), "seed": boot["seed"],
                       "edges_at_0.8": int((prob >= 0.8).sum()),
                       # bars as R's hist() draws them: (a, b], with 0 in the first bar
                       "histogram": np.bincount(np.clip(np.ceil(np.round(prob * 10, 9)).astype(int) - 1, 0, 9),
                                                minlength=10).tolist(),
                       "histogram_left_closed": np.histogram(prob, bins=np.linspace(0, 1, 11))[0].tolist(),
                       "edges_per_replicate": reps.sum(axis=1).tolist()}
    dec = ggm3.backward_selection(s, n, decomposable=True)["adjacency"]
    out["standard"]["edges_decomposable"] = int(dec[iu].sum())
    out["standard"]["edges_aic"] = int(ggm3.backward_selection(s, n, criterion="aic", decomposable=True)["adjacency"][iu].sum())

    # --- sensitivity: the same analysis with four genes fewer -----------------------------------------
    # The published figures show 903 = C(43, 2) gene pairs and the supplement has 39 genes, so the
    # paper's models held four genes that ours do not. How much can four genes move a result?
    # Take four of our 39 away and compare the 35-gene result with the 39-gene one on the pairs
    # both have: the 39-gene run stands in for the paper and the 35-gene run for ours.
    pos = {p: k for k, p in enumerate(pairs)}
    rng = np.random.default_rng([a.seed, 4])
    out["leave_four_out"] = []
    for t in range(LEAVE_RUNS):
        drop = sorted(rng.choice(q, 4, replace=False).tolist())
        keep = [k for k in range(q) if k not in drop]
        xs = x[:, keep]
        iu2 = np.triu_indices(len(keep), 1)
        idx = [pos[(keep[i], keep[j])] for i, j in zip(*iu2)]
        f2 = ggm3.frequentist_graph(xs, alpha=ALPHA)["adjacency"][iu2]
        full = fa[iu][idx]
        entry = {"left_out": [names[k] for k in drop], "pairs": idx,
                 "edge": [bool(v) for v in f2],
                 "edges": int(f2.sum()), "edges_full_run": int(full.sum()),
                 "edges_only_without_the_four": int((f2 & ~full).sum()),
                 "edges_only_with_the_four": int((~f2 & full).sum()),
                 "theta_before": r6(ggm3.latent_graph(xs, candidates=c, theta_candidates=0.0)["theta"][iu2]),
                 "theta_after": r6(ggm3.latent_graph(xs, candidates=c, theta_candidates=1.0)["theta"][iu2])}
        if t < LEAVE_STANDARD:
            s2 = ggm3.backward_selection(np.cov(xs, rowvar=False), n)["adjacency"][iu2]
            entry["standard_edge"] = [bool(v) for v in s2]
            entry["standard_edges"] = int(s2.sum())
            entry["standard_edges_full_run"] = int(sa[iu][idx].sum())
            entry["standard_calls_changed"] = int((s2 != sa[iu][idx]).sum())
        out["leave_four_out"].append(entry)

    # --- Table 2: which pathways attach ---------------------------------------------------------------
    dropped = [k for k in range(len(pairs)) if tb[k] - ta[k] > DROP]
    dpairs = [pairs[k] for k in dropped]
    lists = ggm3.well_attaching(x, c, dpairs, alpha=ALPHA)
    out["attach"] = {"pairs": [list(p) for p in dpairs], "list_sizes": [int(len(l)) for l in lists]}
    out["table2"] = attach_table(lists, dpairs, pathway, cand_path, a.random, a.seed)
    out["table2"]["published"] = TABLE2
    # the same with other random lists (the noise of the randomization) and other readings
    out["table2"]["other_seeds"] = {
        str(sd): {k: v["significant"] for k, v in attach_table(lists, dpairs, pathway, cand_path, a.random, sd).items()}
        for sd in (a.seed + 1, a.seed + 2, a.seed + 3, a.seed + 4)}
    alt_share = attach_table(lists, dpairs, pathway, cand_path, a.random, a.seed, share="pathway")
    out["table2"]["share_of_pathway"] = {k: v["significant"] for k, v in alt_share.items()}
    out["table2"]["above_all_random"] = {k: sorted(p for p, w in v["pathways"].items() if w["above_all_random"])
                                         for k, v in out["table2"].items() if k in ("both", "MEP", "MVA")}

    # --- which genes the four pathways attach to ----------------------------------------------------
    # The paper names, for four pathways, the isoprenoid genes they are "predominantly linked" to
    # and gives no rule. Ours: a gene's score for a pathway is the number of that pathway's genes
    # in the well-attaching lists of the dropped pairs the gene is part of; the genes with the
    # highest scores, as many as the paper names, are compared with the paper's.
    cp = np.array(cand_path)
    out["attach_genes"] = {}
    for pw, named in ATTACH_GENES.items():
        score = np.zeros(q)
        norm = np.zeros(q)
        member = cp == pw
        for (i, j), l in zip(dpairs, lists):
            hits = int(member[l].sum())
            for g in (i, j):
                score[g] += hits
                norm[g] += hits / max(len(l), 1)
        have = [g for g in named if g in ix]
        top = [names[k] for k in np.argsort(-score, kind="stable")[:len(named)] if score[k] > 0]
        top_norm = [names[k] for k in np.argsort(-norm, kind="stable")[:len(named)] if norm[k] > 0]
        out["attach_genes"][pw] = {
            "named": named, "named_in_data": have, "top": top, "shared": sorted(set(top) & set(named)),
            "top_by_share": top_norm, "shared_by_share": sorted(set(top_norm) & set(named)),
            "named_with_any": sorted(g for g in have if score[ix[g]] > 0),
            "genes_with_any": int((score > 0).sum()),
            "scores": {names[k]: int(score[k]) for k in np.argsort(-score, kind="stable") if score[k] > 0}}

    # --- Figure 5: does hierarchical clustering put the downstream genes next to the isoprenoid genes? -
    # The paper clusters the isoprenoid genes and the 795 others on the distance 1 - |correlation|
    # and sees no positional association. The linkage is not given. Ours: the distance, in leaves of
    # the dendrogram, from each downstream gene to the nearest isoprenoid gene of its side (MEP:
    # plastoquinone, carotenoid, chlorophyll; MVA: plastoquinone, phytosterol), against the same
    # for random sets of the other genes.
    from scipy.cluster.hierarchy import leaves_list, linkage
    from scipy.spatial.distance import squareform
    allx = np.hstack([x, c])
    dist = 1.0 - np.abs(ggm3.correlation(allx))
    np.fill_diagonal(dist, 0.0)
    cond = squareform((dist + dist.T) / 2.0, checks=False)
    sides = {"MEP": ["Plastoquinonebiosynthesis", "Carotenoidbiosynthesis", "PorphyrinChlorophyllmetabolism"],
             "MVA": ["Plastoquinonebiosynthesis", "Phytosterolbiosynthesis"]}
    out["clustering"] = {}
    for method in ("average", "complete", "single"):
        order = leaves_list(linkage(cond, method=method))
        leaf = np.empty(len(order), int)
        leaf[order] = np.arange(len(order))
        rng = np.random.default_rng([a.seed, 5])
        res = {}
        for side, pws in sides.items():
            iso = np.sort(leaf[[k for k in range(q) if pathway[k] == side]])
            down = np.array([q + k for k, p in enumerate(cand_path) if p in pws])

            def stat(idx):
                pos_ = leaf[idx]
                k = np.clip(np.searchsorted(iso, pos_), 1, len(iso) - 1)
                return float(np.minimum(np.abs(pos_ - iso[k - 1]), np.abs(pos_ - iso[k])).mean())

            obs = stat(down)
            rnd = np.array([stat(q + rng.choice(len(cand_path), size=len(down), replace=False)) for _ in range(1000)])
            res[side] = {"downstream_genes": int(len(down)), "mean_leaf_distance": round(obs, 2),
                         "random_mean": round(float(rnd.mean()), 2),
                         "share_random_at_most": round(float((rnd <= obs).mean()), 3)}
        out["clustering"][method] = res

    # --- the text's statements about the networks ---------------------------------------------------
    def among(adj, group):
        g = [ix[v] for v in group]
        return int(sum(adj[i, j] for a_, i in enumerate(g) for j in g[a_ + 1:]))

    mep = ["DXR", "MCT", "CMK", "MECPS"]
    mva4 = ["AACT2", "MK", "MPDC1", "FPPS2"]
    mva7 = ["AACT2", "HMGS", "HMGR2", "MK", "MPDC1", "FPPS1", "FPPS2"]
    mva_genes = [g for g in names if pathway[ix[g]] == "MVA"]
    boot_adj = np.zeros((q, q), bool)
    boot_adj[iu] = prob >= 0.8
    boot_adj |= boot_adj.T
    nb = lambda adj, g: sorted(names[k] for k in np.flatnonzero(adj[ix[g]]))  # noqa: E731
    out["network"] = {
        "mep_module_edges": among(fa, mep),
        "mva4_edges": among(fa, mva4),
        "mva7_edges": among(fa, mva7),
        "aact1_neighbours": nb(fa, "AACT1"), "hmgr1_neighbours": nb(fa, "HMGR1"),
        "aact1_to_mep_module": int(sum(fa[ix["AACT1"], ix[g]] for g in mep)),
        "hmgr1_to_mep_module": int(sum(fa[ix["HMGR1"], ix[g]] for g in mep)),
        "aact1_other_mva": [g for g in nb(fa, "AACT1") if g in mva_genes and g != "HMGR1"],
        "hmgr1_other_mva": [g for g in nb(fa, "HMGR1") if g in mva_genes and g != "AACT1"],
        "corr_aact1_mep": [round(float(r[ix["AACT1"], ix[g]]), 4) for g in mep],
        "corr_hmgr1_mep": [round(float(r[ix["HMGR1"], ix[g]]), 4) for g in mep],
        "ippi1_to_mva4": int(sum(fa[ix["IPPI1"], ix[g]] for g in mva4)),
        "ggpps12_to_mva4": int(sum(fa[ix["GGPPS12"], ix[g]] for g in mva4)),
        "ippi1_to_mva7": int(sum(fa[ix["IPPI1"], ix[g]] for g in mva7)),
        "ggpps12_to_mva7": int(sum(fa[ix["GGPPS12"], ix[g]] for g in mva7)),
        "corr_ippi1_mva4": [round(float(r[ix["IPPI1"], ix[g]]), 4) for g in mva4],
        "corr_ggpps12_mva4": [round(float(r[ix["GGPPS12"], ix[g]]), 4) for g in mva4],
        "aact2_degree_bootstrap_0.8": int(boot_adj[ix["AACT2"]].sum()),
        "corr_aact2": {g: round(float(r[ix["AACT2"], ix[g]]), 4) for g in ("MK", "MPDC1", "FPPS2")},
        "aact2_frequentist": {g: bool(fa[ix["AACT2"], ix[g]]) for g in ("MK", "MPDC1", "FPPS2")},
        "frequentist_edges": [[names[i], names[j]] for i, j in pairs if fa[i, j]],
        "bootstrap_edges_0.8": [[names[i], names[j]] for k, (i, j) in enumerate(pairs) if prob[k] >= 0.8],
    }

    # --- agreement between the selected edges and the absolute correlation (the claim of Figure 4) --
    def auc(score, label):
        label = np.asarray(label, bool)
        if label.all() or not label.any():
            return None
        rk = rankdata(score)
        return round(float((rk[label].sum() - label.sum() * (label.sum() + 1) / 2) / (label.sum() * (~label).sum())), 4)

    ar = np.abs(r[iu])
    out["agreement"] = {
        "auc_frequentist": auc(ar, fa[iu]), "auc_standard": auc(ar, sa[iu]),
        "auc_bootstrap_0.8": auc(ar, prob >= 0.8),
        # rank correlations with average ranks for ties; theta is rounded to 6 decimals first, so that
        # values that differ only in the rounding of the iteration count as tied on every processor
        "spearman_theta": round(float(np.corrcoef(rankdata(ar), rankdata(np.round(tb, 6)))[0, 1]), 4),
        "spearman_bootstrap": round(float(np.corrcoef(rankdata(ar), rankdata(prob))[0, 1]), 4),
        "low_corr_high_bootstrap": int(((ar < 0.2) & (prob >= 0.5)).sum()),
        "low_corr_high_theta": int(((ar < 0.2) & (tb >= 0.5)).sum()),
        "min_corr_frequentist_edge": round(float(ar[fa[iu]].min()), 4),
    }

    # --- variants behind the causes (hypothesis tests; never cited as agreement) --------------------
    v = {}
    v["frequentist_with_marginal_test"] = int(ggm3.frequentist_graph(x, include_marginal=True)["adjacency"][iu].sum())
    v["frequentist_bonferroni"] = int(ggm3.frequentist_graph(x, adjust="bonferroni")["adjacency"][iu].sum())
    v["frequentist_raw_scale"] = int(ggm3.frequentist_graph(np.exp(x))["adjacency"][iu].sum())
    v["frequentist_903_tests"] = int((np.sort(f["p_max"][iu]) * 903 / np.arange(1, len(pairs) + 1) < ALPHA).nonzero()[0].max() + 1) \
        if (np.sort(f["p_max"][iu]) * 903 / np.arange(1, len(pairs) + 1) < ALPHA).any() else 0
    # convergence of the conventional model: the same selection with a 100 times looser fit
    loose = ggm3.backward_selection(s, n, tol=1e-8)["adjacency"]
    v["standard_edges_fit_tolerance_1e-8"] = int(loose[iu].sum())
    v["standard_calls_changed_fit_tolerance_1e-8"] = int((loose != sa)[iu].sum())
    out["variants"] = v
    out["correlation_raw_scale"] = r6(ggm3.correlation(np.exp(x))[iu])
    out["variant_theta"] = {
        "theta_candidates_0.1": r6(ggm3.latent_graph(x, candidates=c, theta_candidates=0.1)["theta"][iu]),
        "theta_after_candidates_0.9": r6(ggm3.latent_graph(x, candidates=c, theta_candidates=0.9)["theta"][iu]),
    }
    Path(a.out).write_text(json.dumps(out, indent=0))
    print("frequentist edges", out["frequentist"]["edges"], "| standard", out["standard"]["edges"],
          "| bootstrap >= 0.8:", out["standard"]["edges_at_0.8"], "| dropped pairs", len(dpairs))
    for k in ("both", "MEP", "MVA"):
        print(k, out["table2"][k]["pairs"], out["table2"][k]["significant"])
    print({k: v for k, v in out["network"].items() if not k.endswith("edges_0.8") and k != "frequentist_edges"})
    print(out["agreement"], out["variants"], out["table1"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
