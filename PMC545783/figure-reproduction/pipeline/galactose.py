"""The paper's second application: attach all yeast genes to the network of the nine galactose
genes (Ideker et al. 2001 data, 20 perturbations).

usage: galactose.py GAL.mrna OUT.json [--seed 11] [--random 100]

The paper gives the procedure for the isoprenoid data and says only that 13 genes "attach
significantly well" here. This script applies the same steps: theta of the nine genes before and
after attaching every other gene, the pairs whose theta drops by more than 0.3, and for each of
them the list of genes that explain the correlation (rho_ij|k = 0 accepted at 0.05).

Two things the paper does not give were chosen among the readings tried here, and every reading
is in the output:

* The reference of the ratios. In the file, the nine experiments without galactose that delete a
  gene (columns *R.sam2) are ratios against the wild type without galactose: GAL1 is +0.31 in
  gal1R and -2.87 in wtR. Ideker et al. describe every experiment against the wild type with
  galactose. `common_reference` adds the wtR ratios to those nine; `as_distributed` does not.
* The rule for "significantly frequently". `fdr`: the exact probability that a gene is in at
  least as many random lists of the same sizes, adjusted over all genes by the false discovery
  rate, below 0.05. `maximum`: in more lists than the most frequent gene in 95% of the random
  sets of lists.

The main result is `common_reference` with `fdr`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ggm3  # noqa: E402
from data import GAL_GENES, load_galactose  # noqa: E402

PAPER = {"attached": 13, "known_targets": ["GCY1", "PCL10"], "binding_site": ["MLF3", "YEL057C", "YPL066W"],
         "ideker_candidate": ["YMR318C"]}
WANTED = PAPER["known_targets"] + PAPER["binding_site"] + PAPER["ideker_candidate"]
DROP, ALPHA = 0.3, 0.05


def count_pvalues(sizes, m, counts):
    """P(a given gene is in at least `count` of random lists with these sizes, drawn from m genes)."""
    dist = np.array([1.0])
    for s in sizes:
        p = s / m
        dist = np.r_[dist * (1 - p), 0.0] + np.r_[0.0, dist * p]
    tail = np.cumsum(dist[::-1])[::-1]
    return np.where(counts > 0, tail[np.minimum(counts, len(tail) - 1)], 1.0)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mrna")
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--random", type=int, default=100)
    a = ap.parse_args(argv)
    orfs, names, ratios, lam = load_galactose(a.mrna)
    header = open(a.mrna).readline().rstrip("\n").split("\t")[2:22]
    gal = [orfs.index(o) for o in GAL_GENES]
    genes = list(GAL_GENES.values())
    every = [k for k in range(len(orfs)) if k not in set(gal) and ratios[:, k].std() > 0]
    q = len(gal)
    iu = np.triu_indices(q, 1)
    pairs = list(zip(*[v.tolist() for v in iu]))

    common = ratios.copy()
    wt = header.index("wtR.sig")
    for e, h in enumerate(header):
        if h.endswith("R.sam2"):
            common[e] += ratios[wt]

    def attach(data, rest, start="before", alpha=ALPHA):
        x, c = data[:, gal], data[:, rest]
        m = len(rest)
        after = ggm3.latent_graph(x, candidates=c, theta_candidates=1.0)
        alone = ggm3.latent_graph(x)
        before = ggm3.latent_graph(x, candidates=c, theta_candidates=0.0)
        base = (before if start == "before" else alone)["theta"][iu]
        ta = after["theta"][iu]
        dropped = [p for p, b, t in zip(pairs, base, ta) if b - t > DROP]
        lists = ggm3.well_attaching(x, c, dropped, alpha=alpha)
        counts = np.zeros(m, int)
        for l in lists:
            counts[l] += 1
        label = lambda k: names[rest[k]] if names[rest[k]] in WANTED else (  # noqa: E731
            orfs[rest[k]] if orfs[rest[k]] in WANTED else names[rest[k]])
        res = {"candidates": m,
               "theta_model_only": [round(float(v), 6) for v in alone["theta"][iu]],
               "theta_before": [round(float(v), 6) for v in before["theta"][iu]],
               "theta_after": [round(float(v), 6) for v in ta],
               "iterations": [before["iterations"], after["iterations"]],
               "pairs_dropped": [[genes[i], genes[j]] for i, j in dropped],
               "list_sizes": [int(len(l)) for l in lists],
               "by_count": {str(n): int((counts >= n).sum()) for n in range(1, len(lists) + 1)}}
        # rule 'fdr'
        pv = count_pvalues([len(l) for l in lists], m, counts)
        adj = ggm3.adjust_pvalues(pv, "fdr")
        hit = np.flatnonzero((adj < ALPHA) & (counts > 0))
        hit = hit[np.argsort(-counts[hit], kind="stable")]
        res["fdr"] = {"attached": [{"orf": orfs[rest[k]], "name": names[rest[k]], "lists": int(counts[k]),
                                    "p_adjusted": float(f"{adj[k]:.3g}")} for k in hit],
                      "n_attached": int(len(hit)),
                      "named_by_paper": [g for g in WANTED if g in {label(k) for k in hit}]}
        # rule 'maximum'
        rng = np.random.default_rng(a.seed)
        rmax = []
        for _ in range(a.random):
            rc = np.zeros(m, int)
            for l in lists:
                rc[rng.choice(m, size=len(l), replace=False)] += 1
            rmax.append(int(rc.max()))
        limit = float(np.quantile(rmax, 0.95)) if lists else 0.0
        hit2 = np.flatnonzero(counts > limit) if lists else np.array([], int)
        res["maximum"] = {"random_95_of_max": limit, "n_attached": int(len(hit2)),
                          "attached": [names[rest[k]] for k in hit2],
                          "named_by_paper": [g for g in WANTED if g in {label(k) for k in hit2}]}
        listed = np.flatnonzero(counts > 0)
        res["listed_genes"] = int(len(listed))
        res["listed_named_by_paper"] = [g for g in WANTED if g in {label(k) for k in listed}]
        return res

    main_run = attach(common, every)
    sig = [k for k in every if lam[k].max() >= 45]
    out = {"genes": genes, "experiments": int(ratios.shape[0]), "paper": PAPER,
           "reference": "common_reference", "rule": "fdr", **main_run,
           "significant_genes": int(len(sig) + sum(bool(lam[k].max() >= 45) for k in gal)),
           "variants": {
               "as_distributed": attach(ratios, every),
               "common_reference_theta_from_nine_genes": attach(common, every, start="alone"),
               "common_reference_significant_genes_only": attach(common, sig),
               "common_reference_level_0.01": attach(common, every, alpha=0.01),
               "as_distributed_level_0.01": attach(ratios, every, alpha=0.01),
           }}
    r = np.abs(ggm3.correlation(common[:, gal], common[:, every]))
    pos = {names[k]: n for n, k in enumerate(every)}
    pos.update({orfs[k]: n for n, k in enumerate(every)})
    out["paper_genes_max_correlation"] = {g: round(float(r[:, pos[g]].max()), 3) for g in WANTED if g in pos}
    f = out["fdr"]
    out["found_known_targets"] = [g for g in PAPER["known_targets"] if g in f["named_by_paper"]]
    out["found_binding_site"] = [g for g in PAPER["binding_site"] if g in f["named_by_paper"]]
    Path(a.out).write_text(json.dumps(out, indent=0))
    print("main:", out["pairs_dropped"], out["list_sizes"], "fdr", f["n_attached"], [g["name"] for g in f["attached"]],
          "| maximum", out["maximum"]["n_attached"], "| listed", out["listed_genes"], out["listed_named_by_paper"])
    for k, v in out["variants"].items():
        print("variant", k, ": pairs", len(v["pairs_dropped"]), v["list_sizes"], "fdr", v["fdr"]["n_attached"],
              v["fdr"]["named_by_paper"], "| maximum", v["maximum"]["n_attached"], "| listed", v["listed_genes"],
              v["listed_named_by_paper"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
