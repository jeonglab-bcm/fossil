"""The paper's simulation study: scale-free graphs with 40 nodes, 100 observations, four ways of
ranking the 780 possible edges (Figure 6).

usage: simulate.py OUT.json [--graphs N] [--gammas 2.5,1.5,0.5] [--jobs J] [--seed S]
                            [--beta-max B] [--no-standard] [--check COMMITTED --first K]

The paper gives the graph model in one sentence and omits the rest ("further details are of
technical nature"), and says a full simulation study will be presented elsewhere. That study is
Wille and Buhlmann, Stat Appl Genet Mol Biol 5:1 (2006): its Table 1 has the paper's mean numbers
of edges for 40 nodes (30.45, 49.70, 88.34), and it gives the model used here:

* the number of edges of each node is drawn from a power law with exponent gamma, and the edges
  are joined at random. Here the degrees are 1 to KMAX = 10, which gives those mean numbers of
  edges (the largest degree is not stated);
* each edge i-j has a latent variable that is conditioned on, with two coefficients uniform on
  (-beta_max, beta_max); the 2006 study uses beta_max = 1, 5 and 100. The value here is the one of
  the three whose curves are nearest to the published Figure 6 (see results_notes.json);
* 100 observations are drawn from N(0, inverse concentration matrix).

Each graph and its data use the random stream [seed, gamma index, graph index], so any graph can
be rerun alone. The output holds, per gamma and method, the true positives among the first k
selected edges averaged over the graphs (from which both panels of Figure 6 follow), the average
number of edges, and for each graph the area under its ROC curves and a digest of its four
rankings so that a rerun can be compared (--check).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from multiprocessing import Pool

import numpy as np

import ggm3

Q = 40
N_OBS = 100
KMAX = 10
BETA_MAX = 100.0
METHODS = ("standard", "frequentist", "latent", "pairwise")


def scale_free_graph(gamma, rng, q=Q, kmax=KMAX):
    """A simple graph whose degrees are drawn from the power law P(k) ~ k^-gamma, k = 1..kmax.

    The stubs are joined at random. A pair of stubs that would give a self-loop or repeat an edge
    is put back and matched again; pairs that still cannot be joined are placed by breaking a
    random edge a-b into u-a and v-b. An odd stub is dropped, so every node has its drawn degree
    but at most one."""
    k = np.arange(1, kmax + 1)
    p = k ** (-float(gamma))
    deg = rng.choice(k, size=q, p=p / p.sum())
    stubs = np.repeat(np.arange(q), deg)
    adj = np.zeros((q, q), dtype=bool)
    for _ in range(20):
        if len(stubs) < 2:
            break
        rng.shuffle(stubs)
        left = []
        for a, b in zip(stubs[0::2], stubs[1::2]):
            if a != b and not adj[a, b]:
                adj[a, b] = adj[b, a] = True
            else:
                left += [a, b]
        if len(stubs) % 2:
            left.append(stubs[-1])
        stubs = np.array(left, dtype=int)
    stubs = list(stubs)
    tries = 0
    while len(stubs) >= 2 and tries < 10000:
        tries += 1
        u, v = stubs[0], stubs[1]
        if u != v and not adj[u, v]:
            adj[u, v] = adj[v, u] = True
            stubs = stubs[2:]
            continue
        edges = np.argwhere(np.triu(adj, 1))
        a, b = edges[rng.integers(len(edges))]
        if rng.random() < 0.5:
            a, b = b, a
        if len({u, v, a, b} if u != v else {u, a, b}) == (4 if u != v else 3) and not adj[u, a] and not adj[v, b]:
            adj[a, b] = adj[b, a] = False
            adj[u, a] = adj[a, u] = True
            adj[v, b] = adj[b, v] = True
            stubs = stubs[2:]
        else:
            k2 = int(rng.integers(len(stubs)))
            stubs[1], stubs[k2] = stubs[k2], stubs[1]
    return adj


def precision_matrix(adj, rng, beta_max=BETA_MAX):
    """The concentration matrix of Wille and Buhlmann 2006 (the simulation study the paper
    announces): each edge i-j has a latent variable T = b_ij X_i + b_ji X_j + noise that is
    conditioned on, with b_ij and b_ji uniform on (-beta_max, beta_max). That gives
    1 + sum of b_ik^2 on the diagonal and b_ij b_ji for an edge, a positive definite matrix."""
    q = adj.shape[0]
    omega = np.eye(q)
    for i, j in np.argwhere(np.triu(adj, 1)):
        bi, bj = rng.uniform(-beta_max, beta_max, size=2)
        omega[i, i] += bi * bi
        omega[j, j] += bj * bj
        omega[i, j] += bi * bj
        omega[j, i] += bi * bj
    return omega


def rankings(x, standard=True):
    """Order of the pairs (indices into the upper triangle), strongest first, for each method."""
    n, q = x.shape
    iu = np.triu_indices(q, 1)
    r = ggm3.correlation(x)
    out = {"pairwise": np.argsort(-np.abs(r[iu]), kind="stable")}
    f = ggm3.frequentist_graph(x)
    out["frequentist"] = np.argsort(f["p_max"][iu], kind="stable")
    lat = ggm3.latent_graph(x)
    out["latent"] = np.argsort(-lat["log_theta"][iu], kind="stable")
    if standard:
        sel = ggm3.backward_selection(np.cov(x, rowvar=False), n, full_path=True, newton=True)
        pos = {(int(a), int(b)): k for k, (a, b) in enumerate(zip(*iu))}
        out["standard"] = np.array([pos[e] for e in reversed(sel["removal_order"])])
    return out


def one_graph(args):
    gi, gamma, b, seed, beta_max, standard = args
    rng = np.random.default_rng([seed, gi, b])
    adj = scale_free_graph(gamma, rng)
    omega = precision_matrix(adj, rng, beta_max)
    x = rng.multivariate_normal(np.zeros(Q), np.linalg.inv(omega), size=N_OBS, method="cholesky")
    truth = adj[np.triu_indices(Q, 1)]
    res = {"edges": int(truth.sum()), "tp": {}, "digest": {}}
    for m, order in rankings(x, standard).items():
        res["tp"][m] = np.cumsum(truth[order]).astype(int)
        res["digest"][m] = hashlib.sha256(np.asarray(order, dtype=np.int64).tobytes()).hexdigest()[:16]
    npairs = truth.size
    kk = np.arange(1, npairs + 1)
    res["auc"] = {m: float(np.trapezoid(np.r_[0, tp / truth.sum()], np.r_[0, (kk - tp) / (npairs - truth.sum())]))
                  for m, tp in res["tp"].items()}
    return gi, b, res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--graphs", type=int, default=100)
    ap.add_argument("--gammas", default="2.5,1.5,0.5")
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--seed", type=int, default=2004)
    ap.add_argument("--beta-max", type=float, default=BETA_MAX)
    ap.add_argument("--no-standard", action="store_true")
    ap.add_argument("--check", help="committed simulation.json: run only the first graphs and compare")
    ap.add_argument("--first", type=int, default=2)
    a = ap.parse_args(argv)
    gammas = [float(g) for g in a.gammas.split(",")]
    graphs = a.first if a.check else a.graphs
    tasks = [(gi, g, b, a.seed, a.beta_max, not a.no_standard)
             for gi, g in enumerate(gammas) for b in range(graphs)]
    t0 = time.time()
    if a.jobs > 1:
        # the sparse graphs (gamma 2.5) take longest, so the tasks are not handed out in blocks
        done = []
        with Pool(a.jobs) as pool:
            for k, r in enumerate(pool.imap_unordered(one_graph, tasks, chunksize=1), 1):
                done.append(r)
                if k % 10 == 0:
                    print(f"{k} of {len(tasks)} graphs after {time.time() - t0:.0f} s", file=sys.stderr, flush=True)
        done.sort(key=lambda t: (t[0], t[1]))
    else:
        done = [one_graph(t) for t in tasks]
    if a.check:
        # A rerun of the first graphs against the committed full run. The graphs and their edge
        # counts must be the same; the area under each ROC curve may differ in the last digits on
        # another processor (a tie in a ranking broken the other way), so it is held to 0.002 and
        # the largest difference is printed.
        committed = json.load(open(a.check))
        worst, same = 0.0, 0
        for gi, b, r in done:
            c = committed["gammas"][f"{gammas[gi]:g}"]
            if c["edges"][b] != r["edges"]:
                sys.exit(f"graph {b} of gamma {gammas[gi]:g}: {r['edges']} edges, committed {c['edges'][b]}")
            for m, v in r["auc"].items():
                worst = max(worst, abs(v - c["graph_auc"][m][b]))
                same += r["digest"][m] == c["digests"][m][b]
        print(f"first {graphs} graphs of each gamma: largest difference of an area under the ROC curve "
              f"{worst:.2e}; {same} of {len(done) * len(done[0][2]['auc'])} rankings identical")
        if worst > 2e-3:
            sys.exit("the rerun differs from the committed simulation")
        with open(a.out, "w") as f:
            json.dump(committed, f)
        return 0
    npairs = Q * (Q - 1) // 2
    out = {"q": Q, "n": N_OBS, "kmax": KMAX, "beta_max": a.beta_max, "seed": a.seed,
           "graphs": a.graphs, "pairs": npairs, "gammas": {}}
    for gi, g in enumerate(gammas):
        rs = [r for i, b, r in sorted(done, key=lambda t: (t[0], t[1])) if i == gi]
        edges = np.array([r["edges"] for r in rs])
        entry = {"mean_edges": float(edges.mean()), "edges_se": float(edges.std(ddof=1) / np.sqrt(len(edges))) if len(edges) > 1 else 0.0,
                 "edges": edges.tolist(), "methods": {}, "digests": {}, "graph_auc": {}}
        k = np.arange(1, npairs + 1)
        for m in METHODS:
            if m not in rs[0]["tp"]:
                continue
            tp = np.array([r["tp"][m] for r in rs], dtype=float)
            tpr = (tp / edges[:, None]).mean(axis=0)
            fpr = ((k[None, :] - tp) / (npairs - edges[:, None])).mean(axis=0)
            prop = (tp / k[None, :]).mean(axis=0)
            auc = float(np.trapezoid(np.r_[0, tpr], np.r_[0, fpr]))
            entry["methods"][m] = {"tpr": np.round(tpr, 6).tolist(), "fpr": np.round(fpr, 6).tolist(),
                                   "proportion_true": np.round(prop, 6).tolist(), "auc": round(auc, 6)}
            entry["digests"][m] = [r["digest"][m] for r in rs]
            ga = np.array([r["auc"][m] for r in rs])
            entry["graph_auc"][m] = np.round(ga, 6).tolist()
            entry["methods"][m]["auc_mean"] = round(float(ga.mean()), 6)
            entry["methods"][m]["auc_se"] = round(float(ga.std(ddof=1) / np.sqrt(len(ga))), 6) if len(ga) > 1 else 0.0
        out["gammas"][f"{g:g}"] = entry
    with open(a.out, "w") as f:
        json.dump(out, f)
    print(f"{len(tasks)} graphs in {time.time() - t0:.0f} s; mean edges",
          {g: round(v['mean_edges'], 2) for g, v in out["gammas"].items()},
          {g: {m: v2["auc"] for m, v2 in v["methods"].items()} for g, v in out["gammas"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
