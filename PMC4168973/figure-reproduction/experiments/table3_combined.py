"""Table 3's combined-model columns and the "265 genes": what do they need?

  python3 table3_combined.py DOWNLOADS_DIR PAPER_VALUES_JSON > table3_combined.txt

The paper stars ten of the genomic model's fifteen pathways as kept by the combined model, but
does not list the combined model's pathways or hazard ratios. This asks (1) whether the printed
combined counts of the 30 genes can come from the ten starred pathways alone, (2) how many of the
other 388 pathways must be added so that every printed count is met, and whether hazard ratios
exist that then give the printed weighted counts, and (3) whether such a set also gives the 265
genes shared between the two models' pathways. Sets are found by integer programming
(scipy.optimize.milp), fewest added pathways first. A set found this way is one of many that fit:
it shows what the printed numbers need, not which pathways the paper's model kept.
Not run by the pipeline.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

dl, pv = Path(sys.argv[1]), json.load(open(sys.argv[2]))
gs = {}
for f in ("c2.cp.kegg.v6.0.symbols.gmt", "c2.cp.biocarta.v6.0.symbols.gmt"):
    for line in open(dl / f):
        p = line.rstrip("\n").split("\t")
        gs[p[0]] = set(p[2:])
p15, star, t3 = list(pv["table2_genomic"]), pv["table2_combined_starred"], pv["table3"]
others = [p for p in sorted(gs) if p not in p15]
g15 = set().union(*(gs[p] for p in p15))
gstar = set().union(*(gs[p] for p in star))
print(f"genes in the 15 pathways of the genomic model: {len(g15)}; of them in the ten starred pathways: {len(g15 & gstar)} "
      f"({100 * len(g15 & gstar) / len(g15):.1f}%); paper: 265 shared genes, 'about 60%' (265 of {len(g15)} is {100 * 265 / len(g15):.1f}%)")
need = {g: v[1] - sum(g in gs[p] for p in star) for g, v in t3.items()}
print(f"Table 3, combined count minus the number of starred pathways holding the gene: "
      f"{sum(v > 0 for v in need.values())} of 30 genes need more pathways (1 to {max(need.values())} more), "
      f"{sum(v == 0 for v in need.values())} need none, {sum(v < 0 for v in need.values())} have fewer than the starred pathways give")
cand = [p for p in others if not any(need[g] == 0 and g in gs[p] for g in t3)]
print(f"pathways outside the 15 that hold none of the genes whose count is already met: {len(cand)} of {len(others)}")


def solve(overlap, n_solutions):
    extra = sorted(g15 - gstar)
    n, m = len(cand), (len(extra) if overlap else 0)
    A, lo, hi = [], [], []
    for g in t3:
        r = np.zeros(n + m)
        r[[j for j, p in enumerate(cand) if g in gs[p]]] = 1
        A.append(r); lo.append(need[g]); hi.append(need[g])
    if overlap:   # y_gene = 1 exactly when an added pathway holds the gene; their number is 265 - 248
        for k, u in enumerate(extra):
            r = np.zeros(n + m); r[n + k] = 1
            for j, p in enumerate(cand):
                if u in gs[p]:
                    r[j] = -1
                    r2 = np.zeros(n + m); r2[n + k] = 1; r2[j] = -1
                    A.append(r2); lo.append(0); hi.append(1)
            A.append(r); lo.append(-len(cand)); hi.append(0)
        r = np.zeros(n + m); r[n:] = 1
        A.append(r); lo.append(overlap - len(g15 & gstar)); hi.append(overlap - len(g15 & gstar))
    cost = np.zeros(n + m); cost[:n] = 1
    out = []
    for _ in range(n_solutions):
        res = milp(cost, constraints=LinearConstraint(np.array(A), lo, hi), integrality=np.ones(n + m), bounds=Bounds(0, 1))
        if not res.success:
            break
        x = np.round(res.x[:n]).astype(int)
        added = [cand[j] for j in range(n) if x[j]]
        pw = star + added
        M = np.array([[1.0 if g in gs[p] else 0.0 for p in pw] for g in t3])
        w = np.array([float(v[3]) for v in t3.values()])
        hr = np.linalg.lstsq(M, w, rcond=None)[0]
        out.append((added, float(np.abs(M @ hr - w).max()), len(g15 & set().union(*(gs[p] for p in pw)))))
        r = np.zeros(n + m); r[:n] = 2 * x - 1   # exclude this set
        A.append(r); lo.append(-n); hi.append(x.sum() - 1)
    return out


free = solve(None, 25)
print(f"fewest added pathways that meet all 30 printed combined counts: {len(free[0][0])}")
fit = [s for s in free if s[1] < 5e-9]
print(f"of the first {len(free)} such sets ({min(len(s[0]) for s in free)} to {max(len(s[0]) for s in free)} added pathways), {len(fit)} also admit hazard ratios "
      f"that give all 30 printed weighted counts (residual below 5e-9); genes shared with the genomic model's pathways: "
      f"{min(s[2] for s in fit)} to {max(s[2] for s in fit)}")
print("  first set: " + ", ".join(free[0][0]))
exact = [s for s in solve(265, 5) if s[1] < 5e-9]
print(f"sets that meet the counts, the weighted counts and exactly 265 shared genes: found {len(exact)} among the first 5 with 265"
      + (f"; the first adds {len(exact[0][0])} pathways: " + ", ".join(exact[0][0]) if exact else ""))
