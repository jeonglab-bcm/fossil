"""Table 1, Fig. 6 and Additional file 1 (Figs S1-S32): SGI against non-SGI pairs, per property.

    python ks_tests.py FEATURES.npz OUT_DIR [--calibration CALIBRATION.json] [--supplement S1.DOC]
                       [--network NAME=FEATURES.npz ...]

For the average and the absolute difference of degree, closeness, betweenness and clustering
coefficient, on the binary and the weighted network: the two-sample Kolmogorov-Smirnov D and P
(scipy, two-sided, exact when small, asymptotic otherwise) on every Tong 2004 SGI pair and every
tested non-SGI pair in the network (our main sample), and on the first repeat's 1,500 + 1,500
pairs (a hypothesis test). Densities as R's density() draws them (Gaussian kernel, bandwidth
bw.nrd0, 512 points from min - 3 bw to max + 3 bw), and empirical CDFs at 512 points.

With --calibration and --supplement, each density is also evaluated on 512 points across the x axis
of the published panel that shows it (Fig. 6 from calibration.json, Figs S1-S16 from the drawings in
Additional file 1), in the published units, so that the drawn curve is not a coarse polyline when our
values run far past the axis ("on_axis"). The paper's binary degree and betweenness are normalized
centralities (Figs S1, S5: axes to 0.08 and 0.008); ours are converted for the drawing with
degree / (n - 1) and betweenness / ((n - 1)(n - 2) / 2), n the genes of the network ("units").
For every published panel (densities and CDFs) the share of our pairs that lie more than one pixel
left or right of its axes box is counted on the pairs themselves ("beyond_axis").

With --network, the KS statistic of all 18 features on other networks (genetic.py) goes into
table1.json ("variants"), next to the Methods network's ("all_features"): a hypothesis test against
the published Table 1.

Writes OUT_DIR/table1.json and OUT_DIR/densities.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from fgnssl.network import FEATURE_NAMES
from scipy.stats import ks_2samp

PROPS = ("degree", "closeness", "betweenness", "clustering")
KINDS = (("avg", "Average"), ("diff", "Absolute difference"))


def bw_nrd0(x: np.ndarray) -> float:
    """R's bw.nrd0: 0.9 min(sd, IQR / 1.34) n^(-1/5)."""
    x = np.asarray(x, dtype=float)
    hi = np.std(x, ddof=1)
    q75, q25 = np.quantile(x, [0.75, 0.25])
    lo = min(hi, (q75 - q25) / 1.34)
    if lo == 0:
        lo = hi or abs(x[0]) or 1.0
    return 0.9 * lo * len(x) ** (-0.2)


def r_density(x: np.ndarray, n: int = 512):
    """Gaussian kernel density on R's default grid, by exact summation in chunks."""
    x = np.asarray(x, dtype=float)
    bw = bw_nrd0(x)
    grid = np.linspace(x.min() - 3 * bw, x.max() + 3 * bw, n)
    dens = np.zeros(n)
    for a in range(0, len(x), 20000):
        z = (grid[:, None] - x[None, a:a + 20000]) / bw
        dens += np.exp(-0.5 * z * z).sum(axis=1)
    dens /= len(x) * bw * np.sqrt(2 * np.pi)
    return grid, dens, bw


def kde_on(x: np.ndarray, bw: float, grid: np.ndarray) -> np.ndarray:
    dens = np.zeros(len(grid))
    for a in range(0, len(x), 20000):
        z = (grid[:, None] - x[None, a:a + 20000]) / bw
        dens += np.exp(-0.5 * z * z).sum(axis=1)
    return dens / (len(x) * bw * np.sqrt(2 * np.pi))


def unit_factors(d) -> dict:
    """Published units = factor x ours, for the binary network's normalized centralities."""
    n_all = len(d["genes"])
    n_net = int((d["node_binary_degree"] > 0).sum())
    return {"n_all": n_all, "n_net": n_net,
            "binary/degree": (n_all - 1) / (n_net - 1),            # ours is degree / (n_all - 1)
            "binary/betweenness": 2.0 / ((n_net - 1) * (n_net - 2))}  # ours is the raw count of paths


def all_feature_ks(d) -> dict:
    y = d["y"]
    out = {}
    for net in ("binary", "weighted"):
        X = d[f"X_{net}"]
        out[net] = {nm: round(float(ks_2samp(X[y == 1, i], X[y == 0, i]).statistic), 4) for i, nm in enumerate(FEATURE_NAMES)}
    return out


def main(features: str, out: str, calibration: str | None = None, supplement: str | None = None, networks=()) -> None:
    d = np.load(features)
    y = d["y"]
    units = unit_factors(d)
    axes = {}  # density key -> {panel name: (x0, x1) in published units}
    boxes = {}  # key -> {panel name: (x0, x1, the width of one pixel)}, every published panel that shows the key
    if calibration:
        for k, p in json.loads(Path(calibration).read_text())["fig6"]["panels"].items():
            (v0, p0), (v1, p1) = p["x"]
            l, _, r, _ = p["box"]
            to_v = lambda px: v0 + (px - p0) * (v1 - v0) / (p1 - p0)
            axes.setdefault(f"weighted/diff_{p['property']}", {})[f"fig6.{k}"] = (to_v(l), to_v(r))
            boxes.setdefault(f"weighted/diff_{p['property']}", {})[f"fig6.{k}"] = (to_v(l), to_v(r), abs((v1 - v0) / (p1 - p0)))
    if supplement:
        import supp
        for f in supp.figures(Path(supplement).read_bytes()):
            key = f"{f['network']}/{f['stat']}_{f['property']}"
            boxes.setdefault(key, {})[f"figS{f['number']}"] = (*f["x_limits"], abs(f["x"][1]))
            if f["kind"] == "density":
                axes.setdefault(key, {})[f"figS{f['number']}"] = tuple(f["x_limits"])
    od = Path(out)
    od.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)  # the first repeat's sample, as experiments.py draws it
    pos = rng.choice(np.where(y == 1)[0], 1500, replace=False)
    neg = rng.choice(np.where(y == 0)[0], 1500, replace=False)
    table, dens = {"rows": [], "n_sgi": int((y == 1).sum()), "n_nonsgi": int((y == 0).sum())}, {}
    for kind, kind_label in KINDS:
        for prop in PROPS:
            col = FEATURE_NAMES.index(f"{kind}_{prop}")
            row = {"id": f"{kind}_{prop}", "characteristic": kind_label, "property": prop}
            for net in ("binary", "weighted"):
                X = d[f"X_{net}"][:, col]
                a, b = X[y == 1], X[y == 0]
                r = ks_2samp(a, b)
                s = ks_2samp(X[pos], X[neg])
                row[net] = {"D": float(r.statistic), "P": float(r.pvalue),
                            "sample_D": float(s.statistic), "sample_P": float(s.pvalue),
                            "sgi_median": float(np.median(a)), "nonsgi_median": float(np.median(b)),
                            "sgi_higher": bool(np.median(a) > np.median(b))}
                ga, da, bwa = r_density(a)
                gb, db, bwb = r_density(b)
                qs = np.linspace(0, 1, 512)
                key = f"{net}/{kind}_{prop}"
                c = units.get(f"{net}/{prop}", 1.0)
                on_axis = {}
                for panel, (x0, x1) in axes.get(key, {}).items():
                    grid = np.linspace(x0, x1, 512)  # published units; ours = published / c
                    on_axis[panel] = {"x": [float(x0), float(x1)], "sgi": (kde_on(a, bwa, grid / c) / c).tolist(),
                                      "nonsgi": (kde_on(b, bwb, grid / c) / c).tolist()}
                # the share of our pairs (every pair, not the 512 quantiles) more than one pixel outside the
                # published axes box, to the left and to the right, in each published panel that shows this key
                beyond = {}
                for panel, (x0, x1, px) in boxes.get(key, {}).items():
                    beyond[panel] = {cl: {"left": float(np.mean(v * c < x0 - px)), "right": float(np.mean(v * c > x1 + px)),
                                          "pairs": int(len(v))} for cl, v in (("sgi", a), ("nonsgi", b))}
                dens[key] = {
                    "sgi": {"x": ga.tolist(), "y": da.tolist(), "bw": bwa},
                    "nonsgi": {"x": gb.tolist(), "y": db.tolist(), "bw": bwb},
                    "ecdf_sgi": np.quantile(a, qs).tolist(), "ecdf_nonsgi": np.quantile(b, qs).tolist(),
                    "D": float(r.statistic), "P": float(r.pvalue),
                    "units": c, "on_axis": on_axis, "beyond_axis": beyond,
                }
            table["rows"].append(row)
    table["units"] = units
    table["all_features"] = all_feature_ks(d)
    table["variants"] = {}
    for spec in networks:
        name, _, path = spec.partition("=")
        table["variants"][name] = all_feature_ks(np.load(path))
    (od / "table1.json").write_text(json.dumps(table, indent=1) + "\n")
    def rounded(o):
        if isinstance(o, float):
            return float(f"{o:.6g}")
        if isinstance(o, list):
            return [rounded(x) for x in o]
        if isinstance(o, dict):
            return {k: rounded(v) for k, v in o.items()}
        return o
    with open(od / "densities.json", "w") as f:
        json.dump(rounded(dens), f)
    for row in table["rows"]:
        b, w = row["binary"], row["weighted"]
        print(f"{row['id']:18s} D {b['D']:.4f} {w['D']:.4f}  P {b['P']:.3g} {w['P']:.3g}")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("features")
    ap.add_argument("out")
    ap.add_argument("--calibration")
    ap.add_argument("--supplement")
    ap.add_argument("--network", action="append", default=[])
    a = ap.parse_args()
    main(a.features, a.out, a.calibration, a.supplement, a.network)
