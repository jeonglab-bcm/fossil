"""Score the reproduction against the paper: Table 1, the claims in the text, Figs 1-3.

  compare.py PUBLISHED_DIR CALIB_JSON RUN_DIR FIGS_DIR SEEDS_DIR OUT_DIR

RUN_DIR holds the main run (fit.json, per_n.csv, samples_fig.csv, checks.json); FIGS_DIR the
renders (fig*_ours.png, controls/, hypotheses/, axes_ours.csv, fig3_groups.txt); SEEDS_DIR the
seed-spread and hypothesis runs (seed_*.json, xsd1/, hyp_*.json). Writes OUT_DIR/comparison.json
(one entry per results.json item: values, pixels or check, with layout and the points outside the
published axes; and the claims), OUT_DIR/tables.json (Table 1 published against ours, the seed
spread, the hypothesis runs and the numbers read off the published figures, for the page) and the
overlays OUT_DIR/fig*_overlay.png, OUT_DIR/controls/*_overlay.png, OUT_DIR/hypotheses/*_overlay.png.

Pixels: ink is grey below 170. Figs 2 and 3: inside each published panel box (shrunk by 3 px to
leave out the frame; in Fig. 2 the reference line at 2 and in Fig. 3 the line at 2 are masked), the
score is the smaller of two shares: published ink within 2 px of ours, and ours within 2 px of the
published. Fig. 2 pools its six panels and is also scored panel by panel. Fig. 1 is scored in data
units, the sharper comparison figure-scoring.md names when the ink score is inconclusive: in each
column of the published panel the median ink row (the centre of the cloud of means and the curve
through them), against the fitted curve of ours at that column's n, not clipped to the axes; the
score (pixels) is the share of columns within 2 px, with the median offset and the RMS distance
beside it (data_units). Its controls are those whose curve lands inside the published axes (at least
1% of the columns), our series' and the same kinds of error put on the paper's own curve from Table
1; a control drawn wholly off the panel is listed under data_units.controls_off_axes. Each of our 20
other populations is scored the same way (the panel's noise band, not a control). The ink of each
Fig. 1 panel, scored both ways as for Figs 2 and 3, is kept as supporting detail (ink). Each control
is scored the same way as ours; the pass mark is 0.005 above the best control.

Layout: compare_figure.py (copied from the Paper2Repro skill) on each panel, with the frame lines
found in both pictures, gives the panel-size difference and the ink outside the picture; the axis
limits are the published tick calibration and ours as figures.R drew them (par("usr")).
"""
import csv
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

import compare_figure
import digitize as dg

pub, calib_p, run, figs, seeds, out = map(Path, sys.argv[1:7])
out.mkdir(parents=True, exist_ok=True)
calib = json.loads(calib_p.read_text())
fit = json.loads((run / "fit.json").read_text())
checks = json.loads((run / "checks.json").read_text())
per_n = list(csv.DictReader(open(run / "per_n.csv")))
samples = list(csv.DictReader(open(run / "samples_fig.csv")))
INK, TOL = 170, 2
SIZES = [100, 150, 300, 500, 750, 1000]


# ---------------------------------------------------------------- helpers
def decimals(s):
    s = s.lstrip("<>-")
    return len(s.split(".")[1]) if "." in s else 0


def fmt(x, like):
    """Our value printed like the paper's string `like` (same decimals; '<0.0001' for p)."""
    if like.startswith("<"):
        lim = float(like[1:])
        return like if x < lim else f"{x:.{decimals(like)}f}"
    return f"{x:.{decimals(like)}f}"


def row(table, term, param):
    return next(r for r in table if r["term"] == term and r["param"] == param)


def gray(p):
    return np.asarray(Image.open(p).convert("L"), dtype=float)


def ink_mask(img, panels, masks):
    m = np.zeros(img.shape, bool)
    for pid in panels:
        x0, x1, y0, y1 = calib[pid]["box"]
        m[y0 + 3:y1 - 2, x0 + 3:x1 - 2] = True
    for (axis, lo, hi) in masks:
        if axis == "x":
            m[:, lo:hi + 1] = False
        else:
            m[lo:hi + 1, :] = False
    return (img < INK) & m


def score(pub_img, our_img, panels, masks):
    a = ink_mask(pub_img, panels, masks)
    b = ink_mask(our_img, panels, masks)
    if not a.any() or not b.any():
        return 0.0, 0.0
    da = ndimage.distance_transform_edt(~a)
    db = ndimage.distance_transform_edt(~b)
    return float((db[a] <= TOL).mean()), float((da[b] <= TOL).mean())


def overlay(pub_img, our_img, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    rgb = np.stack([pub_img, our_img, our_img], axis=-1).clip(0, 255).astype(np.uint8)
    Image.fromarray(rgb).save(path, optimize=True)


def px(pid, axis, value):
    c = calib[pid][axis]
    return (value - c["at0"]) / c["per_px"]


def spearman(xs, ys):
    """Spearman's rho and its exact one-sided p (share of orderings with rho at most the observed)."""
    rank = lambda v: np.argsort(np.argsort(v)).astype(float)  # noqa: E731
    rx = rank(xs)
    rho = lambda r: float(np.corrcoef(rx, r)[0, 1])  # noqa: E731
    obs = rho(rank(ys))
    perms = [rho(np.array(p, float)) for p in itertools.permutations(range(len(xs)))]
    return obs, float(np.mean([r <= obs + 1e-12 for r in perms]))


def load_json(p):
    return json.loads(p.read_text()) if p.exists() else None


items = {}
yn = lambda c: "yes" if c else "no"  # noqa: E731

# ---------------------------------------------------------------- the seed spread and the hypothesis runs
spread = [json.loads(p.read_text()) for p in sorted(seeds.glob("seed_*.json"))]
hyp_xsd1 = load_json(seeds / "xsd1" / "fit.json")
hyp_xsd12 = load_json(seeds / "hyp_xsd1.2.json")
hyp_lrm = load_json(seeds / "hyp_lrm.json")
NAMES = {"x": "continuous", "z": "discrete"}


def t1_values(run_, variant="means"):
    t = run_["table1"][variant] if isinstance(run_["table1"], dict) else run_["table1"]
    return {f"{NAMES[r['term']]}.{r['param']}.{k}": r[k] for r in t for k in ("estimate", "se", "t")} | \
        {f"{NAMES[r['term']]}.r2": r["r2"] for r in t if r["param"] == "intercept"}


runs_t1 = [t1_values(fit)] + [t1_values(r) for r in spread]  # ours first, then the 20 other populations

# ---------------------------------------------------------------- Table 1 and R squared
PAPER = {
    "x": {"intercept": ("2.011", "0.00072", "2785.9", "<0.0001"), "inv_n": ("23.9", "0.276", "86.48", "<0.0001")},
    "z": {"intercept": ("-0.898", "0.00065", "-1369.34", "<0.0001"), "inv_n": ("-9.524", "0.251", "-37.92", "<0.0001")},
}
PNAME = {"intercept": "Intercept", "inv_n": "n⁻¹"}
t1 = fit["table1"]["means"]
for term in ("x", "z"):
    fields = []
    for param in ("intercept", "inv_n"):
        r = row(t1, term, param)
        for name, key, exp in zip(("estimate", "SE", "t-value", "Pr(>|t|)"), ("estimate", "se", "t", "p"),
                                  PAPER[term][param]):
            f = {"name": f"{PNAME[param]} {name}", "expected": exp, "observed": fmt(r[key], exp)}
            if key != "p":  # the range of our 21 populations (ours and 20 more)
                f["noise"] = {"runs": [round(v[f"{NAMES[term]}.{param}.{key}"], 10) for v in runs_t1]}
            fields.append(f)
    items[f"table1.{NAMES[term]}"] = {"method": "values", "values": {"fields": fields, "tolerance": {"printed": True}}}
items["text.r2"] = {"method": "values", "values": {"fields": [
    {"name": f"R², {NAMES[t]}", "expected": e, "observed": fmt(row(t1, t, "intercept")["r2"], e),
     "noise": {"runs": [round(v[f"{NAMES[t]}.r2"], 10) for v in runs_t1]}}
    for t, e in (("x", "0.963"), ("z", "0.836"))], "tolerance": {"printed": True}}}

# ---------------------------------------------------------------- the published figures, read in data units
P = {f: gray(pub / f"figure-{f[-1]}.jpg") for f in ("fig1", "fig2", "fig3")}
O = {f: gray(figs / f"{f}_ours.png") for f in ("fig1", "fig2", "fig3")}
ests = {}
for r in samples:
    if r["status"] == "ok":
        ests.setdefault(int(float(r["n"])), []).append(float(r["x"]))
mask2 = {}
for n in SIZES:
    x = round(px(f"fig2.n{n}", "x", 2.0))
    mask2[n] = (x - 2, x + 2)
read_fig2 = {}
for n in SIZES:
    p_ = dg.density_curve(P["fig2"], calib[f"fig2.n{n}"], [mask2[n]])
    o_ = dg.density_curve(O["fig2"], calib[f"fig2.n{n}"], [mask2[n]])
    v = np.asarray(ests[n])
    read_fig2[str(n)] = {"published": p_, "ours_render": o_, "ours_sample_sd": float(v.std(ddof=1)),
                         "ours_sample_mean": float(v.mean())}
y2 = round(px("fig3", "y", 2.0))
read_fig3 = {}
for k, n in enumerate(SIZES, 1):
    b = dg.box_stats(P["fig3"], calib["fig3"], k, [(y2 - 1, y2 + 1)])
    q1, med, q3 = np.percentile(ests[n], [25, 50, 75])
    read_fig3[str(n)] = {"published": b, "ours_sample": {"q1": float(q1), "median": float(med), "q3": float(q3),
                                                          "iqr": float(q3 - q1)},
                         "fig2_published_median": read_fig2[str(n)]["published"]["median"]}

# ---------------------------------------------------------------- claims recomputed from the paper's own numbers
arith = []
for term in ("x", "z"):
    for param in ("intercept", "inv_n"):
        est, se, t, _ = PAPER[term][param]
        implied = abs(float(est) / float(t))
        arith.append({"claim": f"Table 1, {NAMES[term]} {PNAME[param]}: SE = estimate / t",
                      "paper": se, "recomputed": fmt(implied, se), "holds": fmt(implied, se) == se})
# P(x > 2.5) of Additional file 1 from x ~ N(2, 0.7)
pgt = 0.5 * math.erfc((2.5 - 2) / 0.7 / math.sqrt(2))
arith.append({"claim": "Additional file 1: P(x>2.5) for x ~ N(2, 0.7)", "paper": "0.2375",
              "recomputed": f"{pgt:.4f}", "holds": f"{pgt:.4f}" == "0.2375"})
# R² in the text against Table 1's t and the 281 points the Methods state: for a straight-line fit on
# N points R² = t² / (t² + N - 2). Kept beside it: the adjusted R² (what R's summary.lm prints next to
# R²) cut, not rounded, to the printed digits, as the discrete intercept's SE is cut.
N_POINTS = 281
for term, r2p in (("x", "0.963"), ("z", "0.836")):
    t = float(PAPER[term]["inv_n"][2])
    r2 = t * t / (t * t + N_POINTS - 2)
    adj = 1 - (1 - r2) * (N_POINTS - 1) / (N_POINTS - 2)
    arith.append({"claim": f"Text: R² of the {NAMES[term]} fit from Table 1's t ({PAPER[term]['inv_n'][2]}) and the "
                           f"{N_POINTS} sizes the Methods state, R² = t² / (t² + {N_POINTS - 2})",
                  "paper": r2p, "recomputed": fmt(r2, r2p), "holds": fmt(r2, r2p) == r2p,
                  "unrounded": round(r2, 6), "adjusted_r2": round(adj, 6),
                  "adjusted_r2_cut_to_printed": f"{math.floor(adj * 1000) / 1000:.3f}"})
# Methods: "the intercept corresponds to unbiased estimate of the population parameter value". Read
# with the population value as Additional file 1's generating value (2 and -0.9), Table 1's own
# intercept and SE test it: the intercept should lie within 2 of its SEs of that value.
for term, gv in (("x", 2.0), ("z", -0.9)):
    est, se = PAPER[term]["intercept"][:2]
    k = (float(est) - gv) / float(se)
    arith.append({"claim": f"Methods: Table 1's {NAMES[term]} intercept is an unbiased estimate of the population value "
                           f"{gv:g} (Additional file 1), within 2 of Table 1's SE ({se})",
                  "paper": f"{gv:g}", "recomputed": f"{est}, {k:+.1f} SE from it", "holds": abs(k) <= 2,
                  "gap_in_table1_se": round(k, 2)})
n_hold = sum(a["holds"] for a in arith)
items["text.arithmetic"] = {"method": "check", "check": {
    "passed": n_hold == len(arith),
    "detail": (f"{n_hold} of {len(arith)} come back from the paper's own numbers"
               + "".join(f"; not back: {a['claim']} (paper {a['paper']}, recomputed {a['recomputed']})"
                         for a in arith if not a["holds"]))},
    "arithmetic": arith}
# Methods: "the intercept corresponds to unbiased estimate of the population parameter value". The
# parameter is the coefficient of the paper's own population of 100,000, which was never deposited;
# it differs from the generating value (2, -0.9) by the population draw. Table 1's intercept can
# only be set against the coefficients that populations of Additional file 1's design have: the
# logistic fit to each of our 21 populations (ours and seeds 1 to 20). That uses our run, so it is
# a value item of its own, not part of the arithmetic above. How far Table 1's intercept lies from
# the generating value, in Table 1's own SEs, is kept beside it.
pop_coef = {t: [fit["population"]["glm"][t]] + [s_["population"]["glm"][t] for s_ in spread] for t in ("x", "z")}
gen_gap = {}
for term, popv in (("x", 2.0), ("z", -0.9)):
    est, se = PAPER[term]["intercept"][:2]
    gen_gap[NAMES[term]] = {"generating_value": popv, "gap_in_table1_se": round((float(est) - popv) / float(se), 2),
                            "populations": [round(min(pop_coef[term]), 4), round(max(pop_coef[term]), 4)],
                            "inside_range": min(pop_coef[term]) <= float(est) <= max(pop_coef[term])}
# Our run on the same statement: our curve's intercept (the limit of our per-size means) against our
# own population's coefficient, within 2 SE of the intercept (claims c2 and c9 test the same)
own_gap = {t: (row(t1, t, "intercept")["estimate"] - fit["population"]["glm"][t]) / row(t1, t, "intercept")["se"]
           for t in ("x", "z")}
items["text.intercept_population"] = {"method": "values", "values": {"fields": [
    {"name": f"{NAMES[t].capitalize()}: Table 1's intercept against our population's coefficient", "expected": PAPER[t]["intercept"][0],
     "observed": f"{fit['population']['glm'][t]:.3f}", "noise": {"runs": [round(v, 10) for v in pop_coef[t]]}}
    for t in ("x", "z")] + [
    {"name": f"{NAMES[t].capitalize()}, our run: our curve's intercept lies within 2 SE of our population's coefficient",
     "expected": "yes", "observed": yn(abs(own_gap[t]) <= 2)} for t in ("x", "z")],
    "tolerance": {"printed": True}}, "against_generating_value": gen_gap,
    "our_intercept_against_our_population_in_se": {NAMES[t]: round(own_gap[t], 2) for t in ("x", "z")}}
# The number of points behind Table 1: R² = b1² / (b1² + SE² (N - 2)) for a fit on N points
implied_points = {NAMES[t]: round(float(PAPER[t]["inv_n"][0]) ** 2 * (1 - r2) / (r2 * float(PAPER[t]["inv_n"][1]) ** 2) + 2)
                  for t, r2 in (("x", 0.963), ("z", 0.836))}

# Fig. 2's headings against the curve of Table 1 (beta + b1/n), at the six sizes: the paper against
# itself. A heading is a mean of 1,000 estimates: its Monte Carlo SE is the SD of the published density
# (read off the panel) over sqrt(1000). The curve's SE at n is at most SE(intercept) + SE(b1)/n (the
# covariance is not printed). A gap within 2 x sqrt(MC SE² + curve SE²) is consistent.
heads = {100: "2.262", 150: "2.129", 300: "2.051", 500: "2.019", 750: "2.011", 1000: "2.003"}
sd_ours = {n: next(r for r in fit["six_sizes"] if r["n"] == n and r["term"] == "x")["sd"] for n in heads}
cross = []
for n, h in heads.items():
    curve = 2.011 + 23.9 / n
    mcse = read_fig2[str(n)]["published"]["sd"] / math.sqrt(1000)
    cse = 0.00072 + 0.276 / n
    band = 2 * math.sqrt(mcse ** 2 + cse ** 2)
    # robustness: the same check with our own sample SD in place of the SD read off the figure
    band_o = 2 * math.sqrt((sd_ours[n] / math.sqrt(1000)) ** 2 + cse ** 2)
    cross.append({"n": n, "heading": h, "table1_curve": round(curve, 4), "gap": round(float(h) - curve, 4),
                  "mc_se": round(mcse, 4), "curve_se_max": round(cse, 4), "two_se": round(band, 4),
                  "gap_in_se": round((float(h) - curve) / (band / 2), 2), "holds": abs(float(h) - curve) <= band,
                  "with_our_sd": {"sd": round(sd_ours[n], 4), "two_se": round(band_o, 4),
                                  "gap_in_se": round((float(h) - curve) / (band_o / 2), 2),
                                  "holds": abs(float(h) - curve) <= band_o}})
# Fig. 3's medians (read off the published boxes) against the medians of the published Fig. 2
# densities at the same six sizes. Both are medians of the same 1,000 estimates if the two figures
# come from one run; the SE of a median of m estimates is about 1.2533 SD / sqrt(m) (normal shape),
# with the SD read off the Fig. 2 panel, and the SE of the difference of two independent medians
# sqrt(2) times that.
cross3 = []
for n in heads:
    m3 = read_fig3[str(n)]["published"].get("median")
    m2 = read_fig2[str(n)]["published"]["median"]
    se_m = 1.2533 * read_fig2[str(n)]["published"]["sd"] / math.sqrt(1000)
    se_d = math.sqrt(2) * se_m
    cross3.append({"n": n, "fig3_median": None if m3 is None else round(m3, 4), "fig2_median": round(m2, 4),
                   "gap": None if m3 is None else round(m3 - m2, 4), "se_of_difference": round(se_d, 4),
                   "gap_in_se": None if m3 is None else round((m3 - m2) / se_d, 1),
                   "holds": m3 is not None and abs(m3 - m2) <= 2 * se_d})
# Could the two figures, or Fig. 2 and Table 1, come from different populations (or runs) of
# Additional file 1's design? For every ordered pair of our 21 populations (i, j), i != j: population
# i's mean at each size against population j's Table 1 curve, and population i's median against
# population j's median. The paper's gaps are set against the range of those pairwise gaps at each
# size, and the paper's mean gap over n = 150 to 1000 against the share of pairs whose mean gap is at
# least as large in the same direction. The same population (i = j) gives the gaps of one run.
pops_all = [fit] + spread


def six_x(r_, n, k):
    return next(x[k] for x in r_["six_sizes"] if x["n"] == n and x["term"] == "x")


def pair_test(gaps, pair_gap):
    diff, same = [], []
    for i, j in itertools.product(range(len(pops_all)), repeat=2):
        (same if i == j else diff).append([pair_gap(i, j, n) for n in heads])
    diff, same = np.array(diff), np.array(same)
    g = np.array(gaps)
    sign = 1 if g[1:].mean() > 0 else -1
    return {"paper_gaps": dict(zip(map(str, heads), map(float, g))),
            "pairs": len(diff), "range_other_populations": {str(n): [round(float(diff[:, k].min()), 4), round(float(diff[:, k].max()), 4)]
                                                            for k, n in enumerate(heads)},
            "range_same_population": {str(n): [round(float(same[:, k].min()), 4), round(float(same[:, k].max()), 4)]
                                      for k, n in enumerate(heads)},
            "paper_inside_other_populations": {str(n): bool(diff[:, k].min() <= g[k] <= diff[:, k].max()) for k, n in enumerate(heads)},
            "paper_inside_same_population": {str(n): bool(same[:, k].min() <= g[k] <= same[:, k].max()) for k, n in enumerate(heads)},
            "paper_mean_gap_150_1000": round(float(g[1:].mean()), 4),
            "share_of_pairs_as_far": round(float((sign * diff[:, 1:].mean(1) >= sign * g[1:].mean()).mean()), 4)}


curve_of = lambda r_: (row(r_["table1"]["means"], "x", "intercept")["estimate"],  # noqa: E731
                       row(r_["table1"]["means"], "x", "inv_n")["estimate"])
other_pops = {
    "fig2_headings_against_table1": pair_test(
        [c["gap"] for c in cross],
        lambda i, j, n: six_x(pops_all[i], n, "mean") - (curve_of(pops_all[j])[0] + curve_of(pops_all[j])[1] / n)),
    "fig3_medians_against_fig2": pair_test(
        [c["gap"] for c in cross3],
        lambda i, j, n: six_x(pops_all[i], n, "median") - six_x(pops_all[j], n, "median"))}
c1000 = next(c for c in cross3 if c["n"] == 1000)
items["text.figures_vs_table1"] = {"method": "check", "check": {
    "passed": all(c["holds"] for c in cross) and all(c["holds"] for c in cross3),
    "detail": (f"{sum(c['holds'] for c in cross)} of 6 Fig. 2 headings lie within 2 SE of Table 1's curve 2.011 + 23.9/n; "
               + ", ".join(f"n={c['n']} {c['heading']} against {c['table1_curve']:.3f} (2 SE {c['two_se']:.3f})" for c in cross)
               + f". {sum(c['holds'] for c in cross3)} of 6 Fig. 3 medians lie within 2 SE of the medians of the Fig. 2 densities; "
               f"n=1000 {c1000['fig3_median']:.3f} against {c1000['fig2_median']:.3f} ({c1000['gap_in_se']:.1f} SE of the difference)")},
    "cross": cross, "fig3_against_fig2": cross3, "from_other_populations": other_pops}
pop_share = fit["population"]["p_x_gt_2_5"]
items["text.supp_px"] = {"method": "values", "values": {"fields": [
    {"name": "P(x>2.5) in our population of 100,000", "expected": "0.2375", "observed": f"{pop_share:.4f}",
     "noise": {"runs": [pop_share] + [s_["population"]["p_x_gt_2_5"] for s_ in spread]}}],
    "tolerance": {"printed": True}}}

# ---------------------------------------------------------------- claims about our run
b1x = row(t1, "x", "inv_n")["estimate"]
b1z = row(t1, "z", "inv_n")["estimate"]
b0x = row(t1, "x", "intercept")["estimate"]
b0z = row(t1, "z", "intercept")["estimate"]
pop_glm = fit["population"]["glm"]
away = {}
for term in ("x", "z"):
    rs = [r for r in per_n if r["term"] == term]
    pv = abs(pop_glm[term])
    closer = [r for r in rs if abs(float(r["mean"])) <= pv]
    # each size where the mean is not farther from zero: its gap against 2 Monte Carlo SEs of the mean
    noise = [{"n": int(float(r["n"])), "gap": round(pv - abs(float(r["mean"])), 5),
              "two_se": round(2 * float(r["sd"]) / math.sqrt(float(r["used"])), 5)} for r in closer]
    away[term] = {"away": len(rs) - len(closer), "of": len(rs), "closer_at": [c["n"] for c in noise],
                  "closer_within_2se": sum(c["gap"] <= c["two_se"] for c in noise), "closer_detail": noise,
                  "warning_rule_closer_at": [int(float(r["n"])) for r in rs if abs(float(r["mean_warning"])) <= pv],
                  "above_paper_value": sum(float(r["mean"]) > 2 for r in rs) if term == "x" else None}
    # pooled over the 281 sizes: the mean of |mean| - |population coefficient|, against its Monte Carlo SE
    dist = [abs(float(r["mean"])) - pv for r in rs]
    se_pool = math.sqrt(sum(float(r["sd"]) ** 2 / float(r["used"]) for r in rs)) / len(rs)
    away[term]["pooled"] = {"mean_distance_beyond_population": round(float(np.mean(dist)), 5), "se": round(se_pool, 5),
                            "in_se": round(float(np.mean(dist)) / se_pool, 1)}
items["text.away_from_null"] = {"method": "values", "values": {"fields": [
    {"name": "Continuous: mean estimate farther from zero than our population's coefficient at every size (our reading of 'systematic')",
     "expected": "yes", "observed": yn(away["x"]["away"] == away["x"]["of"])},
    {"name": "Discrete: mean estimate farther from zero than our population's coefficient at every size (our reading of 'systematic')",
     "expected": "yes", "observed": yn(away["z"]["away"] == away["z"]["of"])},
    {"name": "Continuous: pooled over the 281 sizes, the mean lies farther from zero than our population's coefficient by more than 2 Monte Carlo SE",
     "expected": "yes", "observed": yn(away["x"]["pooled"]["in_se"] > 2)},
    {"name": "Discrete: pooled over the 281 sizes, the mean lies farther from zero than our population's coefficient by more than 2 Monte Carlo SE",
     "expected": "yes", "observed": yn(away["z"]["pooled"]["in_se"] > 2)},
    {"name": "Continuous coefficient: b1 > 0 (bias away from zero)", "expected": "yes", "observed": yn(b1x > 0)},
    {"name": "Discrete coefficient: b1 < 0 (bias away from zero)", "expected": "yes", "observed": yn(b1z < 0)},
    {"name": "Odds ratio of the continuous exposure at n = 100 (fitted curve) above its large-sample value, away from one",
     "expected": "yes", "observed": yn(math.exp(b0x + b1x / 100) > math.exp(b0x) > 1)},
    {"name": "Odds ratio of the discrete exposure at n = 100 (fitted curve) below its large-sample value, away from one",
     "expected": "yes", "observed": yn(math.exp(b0z + b1z / 100) < math.exp(b0z) < 1)},
], "tolerance": {"printed": True}}, "away_from_population_value": away}
items["text.fit_better_continuous"] = {"method": "values", "values": {"fields": [
    {"name": "R² higher for the continuous than for the discrete coefficient", "expected": "yes",
     "observed": yn(row(t1, "x", "intercept")["r2"] > row(t1, "z", "intercept")["r2"])}] + [
    {"name": f"R², {NAMES[t]} (a part of the comparison)", "expected": e, "observed": fmt(row(t1, t, "intercept")["r2"], e),
     "noise": {"runs": [round(v[f"{NAMES[t]}.r2"], 10) for v in runs_t1]}}
    for t, e in (("x", "0.963"), ("z", "0.836"))], "tolerance": {"printed": True}}}


def skew(v):
    v = np.asarray(v)
    m = v.mean()
    return float(((v - m) ** 3).mean() / ((v - m) ** 2).mean() ** 1.5)


def outlier_share(v):
    v = np.asarray(v)
    q1, q3 = np.percentile(v, [25, 75])
    h = 1.5 * (q3 - q1)
    return float(((v < q1 - h) | (v > q3 + h)).mean())


sk = {n: skew(v) for n, v in ests.items()}
osh = {n: outlier_share(v) for n, v in ests.items()}
rho_sk, p_sk = spearman(SIZES, [sk[n] for n in SIZES])
rho_os, p_os = spearman(SIZES, [osh[n] for n in SIZES])
# Steps between neighbouring sizes against the sampling error: SE of a skewness from m estimates is
# about sqrt(6/m), of a share p about sqrt(p(1-p)/m)
sk_steps = [{"from": a, "to": b, "step": round(sk[b] - sk[a], 5), "se_of_step": round(math.sqrt(6 / len(ests[a]) + 6 / len(ests[b])), 4)}
            for a, b in zip(SIZES, SIZES[1:])]
os_steps = [{"from": a, "to": b, "step": round(osh[b] - osh[a], 5),
             "se_of_step": round(math.sqrt(osh[a] * (1 - osh[a]) / len(ests[a]) + osh[b] * (1 - osh[b]) / len(ests[b])), 4)}
            for a, b in zip(SIZES, SIZES[1:])]
items["text.skewness"] = {"method": "values", "values": {"fields": [
    {"name": "Skewness of the continuous coefficient falls from n = 100 to n = 1000", "expected": "yes",
     "observed": yn(sk[100] > sk[1000])},
    {"name": "Skewness falls with n across the six sizes of Fig. 2 (Spearman's rho < 0, exact one-sided p < 0.05)",
     "expected": "yes", "observed": yn(rho_sk < 0 and p_sk < 0.05)}], "tolerance": {"printed": True}},
    "skewness": sk, "spearman": {"rho": rho_sk, "p": p_sk}, "steps": sk_steps}
items["text.extremes"] = {"method": "values", "values": {"fields": [
    {"name": "Share of extreme estimates (beyond the box-plot whiskers) smaller at n = 1000 than at n = 100",
     "expected": "yes", "observed": yn(osh[1000] < osh[100])},
    {"name": "Largest estimate smaller at n = 1000 than at n = 100", "expected": "yes",
     "observed": yn(max(ests[1000]) < max(ests[100]))},
    {"name": "Share of extreme estimates falls with n across the six sizes (Spearman's rho < 0, exact one-sided p < 0.05)",
     "expected": "yes", "observed": yn(rho_os < 0 and p_os < 0.05)}], "tolerance": {"printed": True}},
    "outlier_share": osh, "largest": {n: max(v) for n, v in ests.items()}, "spearman": {"rho": rho_os, "p": p_os},
    "steps": os_steps}
kx = next(k for k in checks["kernel"] if k["term"] == "x")
kz = next(k for k in checks["kernel"] if k["term"] == "z")
in_band = lambda s: s is not None and -2.5 <= s <= -1.5  # noqa: E731
items["text.kernel"] = {"method": "values", "values": {"fields": [
    {"name": "Continuous: kernel derivative has the sign of -b1/n² at every n from 150 to 1400", "expected": "yes",
     "observed": yn(kx["same_sign_150_1400"])},
    {"name": "Continuous: kernel derivative falls as n⁻² (log-log slope within 2 ± 0.5)", "expected": "yes",
     "observed": yn(in_band(kx["loglog_slope"]))},
    {"name": "Discrete: kernel derivative has the sign of -b1/n² at every n from 150 to 1400", "expected": "yes",
     "observed": yn(kz["same_sign_150_1400"])},
    {"name": "Discrete: kernel derivative falls as n⁻² (log-log slope within 2 ± 0.5)", "expected": "yes",
     "observed": yn(in_band(kz["loglog_slope"]))}], "tolerance": {"printed": True}},
    "loglog_slope": {"x": kx["loglog_slope"], "z": kz["loglog_slope"]},
    "other_rules": [{**r, "slope_in_band": in_band(r["loglog_slope"])} for r in checks.get("kernel_other_rules", [])]}
items["port"] = {"method": "check", "check": checks["port"]}

# Fig. 2 headings: the mean continuous coefficient at each size, with the range of our 21 populations
items["fig2.headings"] = {"method": "values", "values": {"fields": [
    {"name": f"n={n}", "expected": h, "observed": f"{np.mean(ests[n]):.3f}",
     "noise": {"runs": [float(np.mean(ests[n]))] + [next(r for r in s_["six_sizes"] if r["n"] == n and r["term"] == "x")["mean"]
                                                     for s_ in spread]}} for n, h in heads.items()],
    "tolerance": {"printed": True}}}

# ---------------------------------------------------------------- figures
CONTROLS = {
    "fig1": [("other_exposure", "wrong_input", "the other exposure's per-size means and curve, put on this exposure's scale (times the ratio of the two fitted intercepts)"),
             ("no_bias", "near_miss", "per-size means with the fitted bias b1/n taken out"),
             ("every_fit_kept", "near_miss", "every fit kept, separated samples included"),
             ("warning_rule", "near_miss", "only the fits R warns about left out"),
             ("bias_x1.1", "near_miss", "bias b1/n ×1.1"),
             ("bias_x0.9", "near_miss", "bias b1/n ×0.9"),
             ("shift_up", "near_miss", "shifted up by 1% of the axis range"),
             ("shift_down", "near_miss", "shifted down by 1% of the axis range"),
             ("t1_other_exposure", "wrong_input", "the other exposure's curve from Table 1, put on this exposure's scale (times the ratio of Table 1's intercepts)"),
             ("t1_no_bias", "near_miss", "Table 1's curve with its bias b1/n taken out"),
             ("t1_bias_x1.1", "near_miss", "Table 1's curve with its bias b1/n ×1.1"),
             ("t1_bias_x0.9", "near_miss", "Table 1's curve with its bias b1/n ×0.9"),
             ("t1_shift_up", "near_miss", "Table 1's curve shifted up by 1% of the axis range"),
             ("t1_shift_down", "near_miss", "Table 1's curve shifted down by 1% of the axis range")],
    "fig2": [("neighbour_n", "wrong_input", "estimates of the neighbouring sample size in each panel"),
             ("bw_x1.25", "near_miss", "kernel bandwidth ×1.25"),
             ("bw_x0.8", "near_miss", "kernel bandwidth ×0.8"),
             ("shift_right", "near_miss", "shifted right by 1% of the axis range"),
             ("shift_left", "near_miss", "shifted left by 1% of the axis range")],
    "fig3": [("neighbour_n", "wrong_input", "estimates of the neighbouring sample size in each box"),
             ("shift_up", "near_miss", "shifted up by 1% of the axis range"),
             ("shift_down", "near_miss", "shifted down by 1% of the axis range"),
             ("spread_x0.9", "near_miss", "spread around the median ×0.9"),
             ("spread_x1.1", "near_miss", "spread around the median ×1.1")],
}
HYPS = {"fig1": ["population", "xsd1", "seed1"], "fig2": ["xsd1"], "fig3": ["xsd1"]}
fig2_ids = [f"fig2.n{n}" for n in SIZES]
PANELS = {"fig1.continuous": ("fig1", ["fig1.continuous"], []),
          "fig1.discrete": ("fig1", ["fig1.discrete"], []),
          "fig2": ("fig2", fig2_ids, [("x",) + mask2[n] for n in SIZES]),
          "fig3": ("fig3", ["fig3"], [("y", y2 - 2, y2 + 2)])}
OUT_REL = "figure-reproduction/output"
for f in P:
    if P[f].shape != O[f].shape:
        raise SystemExit(f"{f}: render {O[f].shape} is not the published size {P[f].shape}")
    overlay(P[f], O[f], out / f"{f}_overlay.png")
    for name, _, _ in CONTROLS[f]:
        overlay(P[f], gray(figs / "controls" / f"{f}_{name}.png"), out / "controls" / f"{f}_{name}_overlay.png")
    for name in HYPS[f]:
        if (figs / "hypotheses" / f"{f}_{name}.png").exists():
            overlay(P[f], gray(figs / "hypotheses" / f"{f}_{name}.png"), out / "hypotheses" / f"{f}_{name}_overlay.png")


def outputs(f):
    o = [f"{OUT_REL}/figs/{f}_ours.png", f"{OUT_REL}/cmp/{f}_overlay.png"]
    for name, _, _ in CONTROLS[f]:
        o += [f"{OUT_REL}/figs/controls/{f}_{name}.png", f"{OUT_REL}/cmp/controls/{f}_{name}_overlay.png"]
    for name in HYPS[f]:
        if (figs / "hypotheses" / f"{f}_{name}.png").exists():
            o += [f"{OUT_REL}/figs/hypotheses/{f}_{name}.png", f"{OUT_REL}/cmp/hypotheses/{f}_{name}_overlay.png"]
    return o


def pixel_item(ps, ctrls, extra=None):
    best = max(c["score"] for c in ctrls)
    d = {"tolerance_px": TOL, "dpi": 72, "published_near_ours": round(ps[0], 4), "ours_near_published": round(ps[1], 4),
         "threshold": round(min(best + 0.005, 0.999), 4), "controls": ctrls}
    return d | (extra or {})


# Fig. 1: scored both ways on the ink of each panel (ours, each control); and, under its own key, in
# data units: the published centre line against our fitted curves (ours, each control, the paper's
# own curve, the hypothesis runs) and against the curve of each of our 20 other populations (the
# noise band of the population draw, never a control)
def curve_coef(table, term):
    return row(table, term, "intercept")["estimate"], row(table, term, "inv_n")["estimate"]


def du_score(v, centre, tol):
    dlt = v - centre
    return {"share_within_2px": round(float((np.abs(dlt) <= tol).mean()), 4),
            "median_offset": round(float(np.median(dlt)), 5), "rms": round(float(np.sqrt((dlt ** 2).mean())), 5)}


fig1_data = {}
for term, pid in (("x", "fig1.continuous"), ("z", "fig1.discrete")):
    c = calib[pid]
    n_col, centre, _ = dg.centre_line(P["fig1"], c)
    keep = (n_col >= 100) & (n_col <= 1500) & np.isfinite(centre)
    n_col, centre = n_col[keep], centre[keep]
    tol = TOL * abs(c["y"]["per_px"])
    span = c["y"]["usr"][1] - c["y"]["usr"][0]
    t = fit["table1"]
    b0, b1 = curve_coef(t["means"], term)
    other = "z" if term == "x" else "x"
    o0, o1 = curve_coef(t["means"], other)
    curves = {"ours": b0 + b1 / n_col, "no_bias": b0 + 0 * n_col, "bias_x1.1": b0 + 1.1 * b1 / n_col,
              "bias_x0.9": b0 + 0.9 * b1 / n_col, "shift_up": b0 + b1 / n_col + 0.01 * span,
              "shift_down": b0 + b1 / n_col - 0.01 * span,
              "other_exposure": b0 + (b0 / o0) * o1 / n_col}  # wrong input: the other exposure on this scale
    for k, v in (("warning_rule", "means_warning_rule"), ("every_fit_kept", "means_every_fit_kept")):
        a0, a1 = curve_coef(t[v], term)
        curves[k] = a0 + a1 / n_col
    paper0, paper1 = {"x": (2.011, 23.9), "z": (-0.898, -9.524)}[term]
    q0, q1 = {"z": (2.011, 23.9), "x": (-0.898, -9.524)}[term]
    curves["table1_curve"] = paper0 + paper1 / n_col  # the paper's own curve: shows the measure can pass
    # controls built on the paper's own curve, as figures.R draws them (t1_*): they land inside the axes
    curves |= {"t1_other_exposure": paper0 + (paper0 / q0) * q1 / n_col, "t1_no_bias": paper0 + 0 * n_col,
               "t1_bias_x1.1": paper0 + 1.1 * paper1 / n_col, "t1_bias_x0.9": paper0 + 0.9 * paper1 / n_col,
               "t1_shift_up": paper0 + paper1 / n_col + 0.01 * span, "t1_shift_down": paper0 + paper1 / n_col - 0.01 * span}
    # hypothesis curves (never agreement): ours moved to Table 1's intercept; the population with x of SD 1
    curves["hypothesis_population"] = paper0 + b1 / n_col
    if hyp_xsd1:
        h0, h1 = curve_coef(hyp_xsd1["table1"]["means"], term)
        curves["hypothesis_xsd1"] = h0 + h1 / n_col
    sc = {k: du_score(v, centre, tol) for k, v in curves.items()}
    ylo, yhi = sorted(c["y"]["usr"])
    for k, v in curves.items():  # the share of the curve's columns that lie inside the published axes
        sc[k]["inside_axes"] = round(float(((v >= ylo) & (v <= yhi)).mean()), 4)
    bins = {}
    for lo, hi in ((100, 200), (200, 400), (400, 700), (700, 1000), (1000, 1500)):
        m = (n_col >= lo) & (n_col < hi if hi < 1500 else n_col <= hi)
        bins[f"{lo}-{hi}"] = {"published_centre": round(float(np.median(centre[m])), 4),
                              "ours_curve": round(float(np.median(curves["ours"][m])), 4)}
    # every population of the seed spread, scored the same way: the panel's noise band
    seed_sc = {}
    for s_ in spread:
        a0, a1 = curve_coef(s_["table1"]["means"], term)
        seed_sc[str(s_["seed"])] = {**du_score(a0 + a1 / n_col, centre, tol), "intercept": round(a0, 4), "b1": round(a1, 3)}
    band = {k: [min(v[k] for v in seed_sc.values()), max(v[k] for v in seed_sc.values())]
            for k in ("share_within_2px", "median_offset", "rms")}
    rms_all = [sc["ours"]["rms"]] + [v["rms"] for v in seed_sc.values()]
    noise_band = {"populations": len(seed_sc), "what": "our 20 other populations of the same design (seeds 1 to 20), "
                                                       "each its own curve against the published centre line",
                  **band, "best": max(seed_sc, key=lambda k: seed_sc[k]["share_within_2px"]),
                  "ours_rms_rank_of_21": 1 + sum(r < sc["ours"]["rms"] for r in rms_all[1:])}
    fig1_data[pid] = {"columns": int(keep.sum()), "tolerance_data_units": tol, "scores": sc, "by_n": bins,
                      "seed_spread_scores": seed_sc, "noise_band": noise_band}
    # The scored measure of each Fig. 1 panel is the data-unit comparison: the share of the published
    # panel's columns whose centre line lies within 2 px of the curve (the same both ways, so both
    # shares of the pixels block carry it). Its controls are those whose curve lands inside the
    # published axes in at least 1% of the columns: a control drawn wholly off the panel measures
    # nothing there, so it is listed under data_units.controls_off_axes and replaced by the control of
    # the same kind built on the paper's own curve. The pass mark is 0.005 above the best control.
    du_ctrls, off_axes = [], {}
    for name, kind, label in CONTROLS["fig1"]:
        if sc[name]["inside_axes"] >= 0.01:
            du_ctrls.append({"name": label, "kind": kind, "score": sc[name]["share_within_2px"]})
        else:
            off_axes[label] = sc[name]
    s_du = sc["ours"]["share_within_2px"]
    thr_du = round(min(max(c["score"] for c in du_ctrls) + 0.005, 0.999), 4)
    noise_band["above_pass_mark"] = sorted((k for k, v in seed_sc.items() if v["share_within_2px"] >= thr_du), key=int)
    # The ink score both ways, as for Figs 2 and 3: supporting detail, not the verdict
    ink = score(P["fig1"], O["fig1"], [pid], [])
    ctrls = []
    for name, kind, label in CONTROLS["fig1"]:
        ca, cb = score(P["fig1"], gray(figs / "controls" / f"fig1_{name}.png"), [pid], [])
        ctrls.append({"name": label, "kind": kind, "score": round(min(ca, cb), 4)})
    du = {"measure": "in each column of the published panel, the median ink row against our fitted curve at that n, "
                     "not clipped to the axes: the share of columns within 2 px (the scored measure: pixels), the "
                     "median offset and the RMS distance (data units); inside_axes is the share of the curve's "
                     "columns inside the published axes",
          "ours": sc["ours"], "controls": {label: sc[name] for name, _, label in CONTROLS["fig1"]},
          "controls_off_axes": off_axes,
          "table1_curve": sc["table1_curve"],
          "table1_curve_passes": sc["table1_curve"]["share_within_2px"] >= thr_du,
          "noise_band": noise_band}
    ink_block = pixel_item(ink, ctrls)
    ink_block["measure"] = ("the share of published ink within 2 px of ours (our means and curve) and of ours within "
                            "2 px of the published; the smaller is the score; each control scored on its own render")
    items[pid] = {"method": "pixels", "pixels": pixel_item((s_du, s_du), du_ctrls), "outputs": outputs("fig1"),
                  "data_units": du, "ink": ink_block}

# Figs 2 and 3 by ink overlap; Fig. 2 also panel by panel
for item in ("fig2", "fig3"):
    f, panels, masks = PANELS[item]
    a, b = score(P[f], O[f], panels, masks)
    ctrls = []
    for name, kind, label in CONTROLS[f]:
        ca, cb = score(P[f], gray(figs / "controls" / f"{f}_{name}.png"), panels, masks)
        ctrls.append({"name": label, "kind": kind, "score": round(min(ca, cb), 4)})
    items[item] = {"method": "pixels", "pixels": pixel_item((a, b), ctrls), "outputs": outputs(f)}
per_panel = {}
for n, pid in zip(SIZES, fig2_ids):
    m = [("x",) + mask2[n]]
    a, b = score(P["fig2"], O["fig2"], [pid], m)
    cs = {}
    for name, kind, _ in CONTROLS["fig2"]:
        ca, cb = score(P["fig2"], gray(figs / "controls" / f"fig2_{name}.png"), [pid], m)
        cs[name] = {"kind": kind, "score": round(min(ca, cb), 4)}
    best_w = max(v["score"] for v in cs.values() if v["kind"] == "wrong_input")
    best_n = max(v["score"] for v in cs.values() if v["kind"] == "near_miss")
    s = min(a, b)
    per_panel[f"n={n}"] = {"score": round(s, 4), "best_wrong_input": best_w, "best_near_miss": best_n,
                           "threshold": round(max(best_w, best_n) + 0.005, 4), "controls": cs,
                           "reading": "below a wrong input" if s <= best_w else "below a near miss" if s <= best_n else
                           "above the controls"}
items["fig2"]["per_panel"] = per_panel

# Points of ours outside the published axes (drawn clipped there; never moved onto them)
for term, pid in (("x", "fig1.continuous"), ("z", "fig1.discrete")):
    lo, hi = sorted(calib[pid]["y"]["usr"])
    ms = [float(r["mean"]) for r in per_n if r["term"] == term]
    items[pid]["outside_axes"] = {"points": sum(not (lo <= m <= hi) for m in ms), "of": len(ms),
                                  "below": sum(m < lo for m in ms), "above": sum(m > hi for m in ms),
                                  "inside_at_n": [int(float(r["n"])) for r in per_n if r["term"] == term and lo <= float(r["mean"]) <= hi],
                                  "axis": [round(lo, 4), round(hi, 4)]}
out2 = {}
for n in SIZES:
    lo, hi = sorted(calib[f"fig2.n{n}"]["x"]["usr"])
    v = np.asarray(ests[n])
    bw = 0.9 * min(v.std(ddof=1), (np.percentile(v, 75) - np.percentile(v, 25)) / 1.34) * len(v) ** -0.2  # R's bw.nrd0
    from scipy.stats import norm
    mass_out = float(np.mean(norm.cdf((lo - v) / bw) + norm.sf((hi - v) / bw)))
    out2[f"n={n}"] = {"estimates": int(((v < lo) | (v > hi)).sum()), "of": len(v), "below": int((v < lo).sum()),
                      "above": int((v > hi).sum()), "density_mass_outside": round(mass_out, 4), "axis": [round(lo, 4), round(hi, 4)]}
items["fig2"]["outside_axes"] = out2
out3 = {}
lo3, hi3 = sorted(calib["fig3"]["y"]["usr"])
for n in SIZES:
    v = np.asarray(ests[n])
    out3[f"n={n}"] = {"estimates": int(((v < lo3) | (v > hi3)).sum()), "of": len(v), "below": int((v < lo3).sum()),
                      "above": int((v > hi3).sum()), "lowest": round(float(v.min()), 3)}
items["fig3"]["outside_axes"] = {"axis": [round(lo3, 4), round(hi3, 4)], "by_n": out3}


# Layout: each panel's frame measured in both pictures, and the axis limits of both
def frame_box(img, approx, search=6):
    x0, x1, y0, y1 = approx
    ink = img < INK
    col = lambda c: max(range(c - search, c + search + 1), key=lambda x: int(ink[y0 + 8:y1 - 7, x].sum()))  # noqa: E731
    rw = lambda r: max(range(r - search, r + search + 1), key=lambda y: int(ink[y, x0 + 8:x1 - 7].sum()))  # noqa: E731
    return col(x0), col(x1), rw(y0), rw(y1)


usr_ours = {r["id"]: [float(r[k]) for k in ("x0", "x1", "y0", "y1")] for r in csv.DictReader(open(figs / "axes_ours.csv"))}
groups_ours = (figs / "fig3_groups.txt").read_text().split()
frames = {}
for item, (f, panels, _) in PANELS.items():
    sizes_d, lost, axes, rep_p = [], 0.0, [], {}
    for pid in panels:
        pbox, rbox = frame_box(P[f], calib[pid]["box"]), frame_box(O[f], calib[pid]["box"])
        rep, _ = compare_figure.compare(P[f], O[f], pbox=pbox, rbox=rbox)
        sizes_d.append(rep["layout"]["panel_size_difference_px"])
        lost = max(lost, rep["layout"]["ink_outside_frame"])
        rep_p[pid] = {"published_box": list(pbox), "our_box": list(rbox), "shift_px": rep["shift_px"],
                      "same_frame": rep["same_frame"], **rep["layout"]}
        tag = "" if len(panels) == 1 else f"{pid.split('.')[-1].replace('n', 'n=')} "
        for axis, k in (("x", (0, 1)), ("y", (2, 3))):
            axes.append({"axis": f"{tag}{axis}", "published": [round(v, 6) for v in calib[pid][axis]["usr"]],
                         "ours": [round(usr_ours[pid][k[0]], 6), round(usr_ours[pid][k[1]], 6)]})
    if item == "fig3":
        axes.append({"axis": "groups", "published": [f"n={n}" for n in calib["fig3"]["sizes"]], "ours": groups_ours})
    worst = max(sizes_d, key=lambda d: max(abs(d[0]), abs(d[1])))
    items[item]["layout"] = {"panel_size_difference_px": worst, "ink_outside_frame": lost, "axes": axes}
    frames[item] = rep_p

# Hypothesis renders, scored like ours (hypothesis tests, never agreement)
hyp_scores = {}
for name, f, item in (("population", "fig1", "fig1.continuous"), ("population", "fig1", "fig1.discrete"),
                      ("xsd1", "fig1", "fig1.continuous"), ("xsd1", "fig1", "fig1.discrete"),
                      ("seed1", "fig1", "fig1.continuous"), ("seed1", "fig1", "fig1.discrete"),
                      ("xsd1", "fig2", "fig2"), ("xsd1", "fig3", "fig3")):
    pth = figs / "hypotheses" / f"{f}_{name}.png"
    if pth.exists():
        _, panels, masks = PANELS[item]
        ha, hb = score(P[f], gray(pth), panels, masks)
        hyp_scores[f"{item}.{name}"] = {"ink_score": round(min(ha, hb), 4), "published_near": round(ha, 4),
                                        "ours_near": round(hb, 4), "picture": f"{OUT_REL}/figs/hypotheses/{f}_{name}.png"}

# ---------------------------------------------------------------- the seed spread, hypothesis runs and tests
paper_flat = {"continuous.intercept.estimate": 2.011, "continuous.intercept.se": 0.00072, "continuous.intercept.t": 2785.9,
              "continuous.inv_n.estimate": 23.9, "continuous.inv_n.se": 0.276, "continuous.inv_n.t": 86.48,
              "discrete.intercept.estimate": -0.898, "discrete.intercept.se": 0.00065, "discrete.intercept.t": -1369.34,
              "discrete.inv_n.estimate": -9.524, "discrete.inv_n.se": 0.251, "discrete.inv_n.t": -37.92,
              "continuous.r2": 0.963, "discrete.r2": 0.836}
spread_tab = {}
if spread:
    for k, pv in paper_flat.items():
        vals = np.array([t1_values(r)[k] for r in spread])
        spread_tab[k] = {"paper": pv, "min": float(vals.min()), "max": float(vals.max()), "mean": float(vals.mean()),
                         "sd": float(vals.std(ddof=1)), "paper_inside_range": bool(vals.min() <= pv <= vals.max()),
                         "share_below_paper": float((vals < pv).mean())}
    sd1000 = {t: [next(r for r in s_["six_sizes"] if r["n"] == 1000 and r["term"] == t)["sd"] for s_ in spread] for t in ("x", "z")}
    spread_tab["sd_x_at_1000"] = {"min": min(sd1000["x"]), "max": max(sd1000["x"])}
    spread_tab["sd_ratio_z_over_x_at_1000"] = {"min": min(a / b for a, b in zip(sd1000["z"], sd1000["x"])),
                                               "max": max(a / b for a, b in zip(sd1000["z"], sd1000["x"]))}
    spread_tab["fig2_headings"] = {}
    for n, h in heads.items():
        ms = [next(r for r in s_["six_sizes"] if r["n"] == n and r["term"] == "x")["mean"] for s_ in spread]
        spread_tab["fig2_headings"][str(n)] = {"paper": float(h), "min": min(ms), "max": max(ms),
                                               "paper_inside_range": min(ms) <= float(h) <= max(ms)}
    pops = [s_["population"]["glm"] for s_ in spread]
    spread_tab["population_glm"] = {k: {"min": min(p[k] for p in pops), "max": max(p[k] for p in pops)} for k in ("x", "z")}
    shares = [s_["population"]["p_x_gt_2_5"] for s_ in spread]
    spread_tab["p_x_gt_2_5"] = {"min": min(shares), "max": max(shares)}

# The floor on Table 1's SEs: residual variance of our per-size means around our curve from the sizes
# where no sample is left out under any rule (n >= 375; the largest size with a sample left out is
# fit.json dropped.largest_n_with_drop), against the whole residual variance the paper's SE implies
floor = {}
largest_drop = fit["dropped"]["largest_n_with_drop"] or 0
for term, se_p in (("x", 0.276), ("z", 0.251)):
    rs = [r for r in per_n if r["term"] == term]
    n_ = np.array([float(r["n"]) for r in rs])
    m_ = np.array([float(r["mean"]) for r in rs])
    u = 1 / n_
    U = np.c_[np.ones_like(u), u]
    res = m_ - U @ np.linalg.lstsq(U, m_, rcond=None)[0]
    sxx = float(((u - u.mean()) ** 2).sum())
    big = n_ > largest_drop
    paper_s2 = se_p ** 2 * sxx
    ours_big = float((res[big] ** 2).sum() / (len(n_) - 2))
    mc_big = float(sum(float(r["sd"]) ** 2 / float(r["used"]) for r, b in zip(rs, big) if b) / (len(n_) - 2))
    floor[NAMES[term]] = {"sizes_without_drops": f"n > {largest_drop}", "paper_residual_variance": paper_s2,
                          "ours_from_those_sizes_alone": ours_big, "monte_carlo_expectation_from_those_sizes": mc_big,
                          "ratio_ours_to_paper": ours_big / paper_s2, "ratio_mc_to_paper": mc_big / paper_s2}
# The six sizes as the paper's other summaries would give them: median, and log of the mean odds ratio
summaries = {str(n): {"mean": float(np.mean(ests[n])), "median": float(np.median(ests[n])),
                      "log_mean_odds_ratio": float(np.log(np.mean(np.exp(ests[n])))), "heading": float(heads[n])} for n in SIZES}
median_curve = {}
for term in ("x", "z"):
    rs = [r for r in per_n if r["term"] == term]
    n_ = np.array([float(r["n"]) for r in rs])
    md = np.array([float(r["median"]) for r in rs])
    U = np.c_[np.ones_like(n_), 1 / n_]
    median_curve[NAMES[term]] = dict(zip(("intercept", "b1"), map(float, np.linalg.lstsq(U, md, rcond=None)[0])))


def hyp_row(h):
    if not h:
        return None
    v = t1_values(h)
    six = {f"{r['n']}.{r['term']}": {"mean": r["mean"], "sd": r["sd"]} for r in h["six_sizes"]}
    return {"table1": v, "six_sizes": six, "x_sd": h.get("x_sd"), "fitter": h.get("fitter", "glm"),
            "p_x_gt_2_5": (h.get("population") or {}).get("p_x_gt_2_5")}


# Higher-order terms: is the gap between our simulated b1 and the analytic first-order b1 a 1/n² term
# at small n? The curve refitted with a b2/n² term, and the first-order curve refitted on the larger
# sizes only (n above the largest size with a sample left out, and n > 500).
def ols(U, y):
    b = np.linalg.lstsq(U, y, rcond=None)[0]
    e = y - U @ b
    s2 = float(e @ e) / (len(y) - U.shape[1])
    return [float(v) for v in b], [float(v) for v in np.sqrt(np.diag(np.linalg.inv(U.T @ U)) * s2)]


higher_order = {}
for term in ("x", "z"):
    rs = [r for r in per_n if r["term"] == term]
    n_ = np.array([float(r["n"]) for r in rs])
    m_ = np.array([float(r["mean"]) for r in rs])
    u = 1 / n_
    b, se = ols(np.c_[np.ones_like(u), u, u * u], m_)
    h = {"with_b2": {"intercept": b[0], "b1": b[1], "b2": b[2], "se": dict(zip(("intercept", "b1", "b2"), se))}}
    for lab, lo in ((f"n_gt_{largest_drop}", largest_drop), ("n_gt_500", 500)):
        k = n_ > lo
        b, se = ols(np.c_[np.ones(int(k.sum())), u[k]], m_[k])
        h[lab] = {"sizes": int(k.sum()), "intercept": b[0], "b1": b[1], "se": dict(zip(("intercept", "b1"), se))}
    h["analytic_b1"] = fit["analytic_b1"]["at_population_fit"][term]
    higher_order[NAMES[term]] = h

# The information bound at n = 1000 (simulate.R): the large-sample SD of the continuous coefficient
# for populations of Additional file 1's design, against the SD read off the published Fig. 2 panel
info = fit.get("information")
if info:
    pub_sd = read_fig2["1000"]["published"]["sd"]
    info = {**info, "published_fig2_sd_at_1000": pub_sd, "ours_sample_sd_at_1000": read_fig2["1000"]["ours_sample_sd"],
            "information_needed_vs_ours": (info["ours"]["sd_at_1000"]["x"] / pub_sd) ** 2,
            "information_needed_vs_least_of_seeds": (min(info["seeds_1_20_sd_at_1000"]["x"]) / pub_sd) ** 2}

hyps = {"x_sd_1": hyp_row(hyp_xsd1), "x_sd_1.2": hyp_row(hyp_xsd12), "lrm_fitting": hyp_row(hyp_lrm)}
tables = {
    "table1": [{"key": k, "paper": v, "ours": t1_values(fit)[k], "ours_all_estimates": t1_values(fit, "all")[k],
                "sensitivity_warning_rule": t1_values(fit, "means_warning_rule")[k],
                "sensitivity_every_fit_kept": t1_values(fit, "means_every_fit_kept")[k],
                "hypothesis_x_sd_1": hyps["x_sd_1"]["table1"][k] if hyps["x_sd_1"] else None,
                "hypothesis_x_sd_1_2": hyps["x_sd_1.2"]["table1"][k] if hyps["x_sd_1.2"] else None,
                "hypothesis_lrm_fitting": hyps["lrm_fitting"]["table1"][k] if hyps["lrm_fitting"] else None}
               for k, v in paper_flat.items()],
    "seed_spread": {"seeds": [s_["seed"] for s_ in spread], "fields": spread_tab},
    "population": fit["population"], "analytic_b1": fit["analytic_b1"],
    "analytic_b1_x_sd_1": hyp_xsd1["analytic_b1"] if hyp_xsd1 else None,
    "analytic_b1_x_sd_1_2": hyp_xsd12["analytic_b1"] if hyp_xsd12 else None,
    "six_sizes": fit["six_sizes"],
    "six_sizes_x_sd_1": hyp_xsd1["six_sizes"] if hyp_xsd1 else None,
    "hypotheses": hyps,
    "dropped": {k: v for k, v in fit["dropped"].items() if k != "by_n"},
    "arithmetic": arith, "implied_points_behind_table1": implied_points,
    "intercepts_against_populations": {"populations": {NAMES[t]: [round(v, 6) for v in pop_coef[t]] for t in pop_coef},
                                       "against_generating_value": gen_gap},
    "skewness": sk, "skewness_steps": sk_steps, "outlier_share": osh, "outlier_steps": os_steps,
    "kernel_loglog_slope": {"x": kx["loglog_slope"], "z": kz["loglog_slope"]},
    "kernel_other_rules": items["text.kernel"]["other_rules"],
    "hypothesis_scores": hyp_scores,
    "figures_vs_table1": cross, "fig3_medians_against_fig2": cross3, "figures_from_other_populations": other_pops,
    "read_off_published": {"fig2": read_fig2, "fig3": read_fig3},
    "fig1_data_units": fig1_data,
    "fig2_per_panel": per_panel,
    "outside_axes": {"fig1.continuous": items["fig1.continuous"]["outside_axes"],
                     "fig1.discrete": items["fig1.discrete"]["outside_axes"], "fig2": out2, "fig3": out3},
    "frames": frames,
    "residual_floor": floor,
    "summaries_six_sizes": summaries, "median_curve": median_curve,
    "higher_order": higher_order, "information": info,
    "away_from_null": away,
}

# ---------------------------------------------------------------- the paper's conclusions, tested on our run
def cv_size(term, limit=0.25):
    """Smallest n whose estimates have SD / |population coefficient| at most `limit` (None: not within 1500)."""
    for r in per_n:
        if r["term"] == term and float(r["sd"]) / abs(pop_glm[term]) <= limit:
            return int(float(r["n"]))
    return None


claims = {}
signs = b1x > 0 and b1z < 0
every = [away[t]["away"] == away[t]["of"] for t in ("x", "z")]
claims["c1"] = {"result": "holds" if signs and all(every) else "partly" if signs else "fails",
                "detail": f"b1 {b1x:.1f} and {b1z:.2f}; mean farther from zero than our population's coefficient at "
                          f"{away['x']['away']} and {away['z']['away']} of 281 sizes"}
gap = {}
for term in ("x", "z"):
    rs = [(float(r["n"]), abs(float(r["mean"]) - pop_glm[term])) for r in per_n if r["term"] == term]
    gap[term] = (np.mean([g for n, g in rs if n <= 200]), np.mean([g for n, g in rs if n >= 1000]))
ok2 = [gap[t][0] > gap[t][1] for t in ("x", "z")]
# the limit of the means (the curve's intercept) against our population's coefficient, in the intercept's SE
lim2 = {}
for term in ("x", "z"):
    b0r = row(t1, term, "intercept")
    lim2[term] = (b0r["estimate"] - pop_glm[term]) / b0r["se"]
at_pop = [abs(lim2[t]) <= 2 for t in ("x", "z")]
both2 = [a_ and b_ for a_, b_ in zip(ok2, at_pop)]
claims["c2"] = {"result": "holds" if all(both2) else "partly" if any(ok2) or any(at_pop) else "fails",
                "detail": "mean distance from our population's coefficient at n = 100 to 200 against n = 1000 to 1500: "
                          + "; ".join(f"{NAMES[t]} {gap[t][0]:.4f} against {gap[t][1]:.4f}" for t in ("x", "z"))
                          + "; the limit of the means (the curve's intercept) against our population's coefficient: "
                          + "; ".join(f"{NAMES[t]} {row(t1, t, 'intercept')['estimate']:.4f} against {pop_glm[t]:.4f}, "
                                      f"{lim2[t]:+.1f} SE" for t in ("x", "z"))}
se_x, se_z = row(t1, "x", "inv_n")["se"], row(t1, "z", "inv_n")["se"]
differ = abs(abs(b1x) - abs(b1z)) > 2 * math.hypot(se_x, se_z)
kern_ok = [kx["same_sign_150_1400"] and in_band(kx["loglog_slope"]), kz["same_sign_150_1400"] and in_band(kz["loglog_slope"])]
c2_holds = claims["c2"]["result"] == "holds"
claims["c3"] = {"result": "holds" if signs and differ and c2_holds and all(kern_ok) else "partly" if signs or differ else "fails",
                "detail": f"|b1| {abs(b1x):.1f} and {abs(b1z):.2f} (2 SE of the difference {2 * math.hypot(se_x, se_z):.2f}; "
                          f"the paper's 23.9 and 9.524, so our |b1| ratio {abs(b1x) / abs(b1z):.1f} against the paper's "
                          f"{23.9 / 9.524:.1f}); both slopes point away from zero: {yn(signs)}; the means approach the "
                          f"population value (c2): {claims['c2']['result']}; kernel derivative with the sign of -b1/n² and "
                          f"a log-log slope within 2 ± 0.5: continuous {yn(kern_ok[0])} (slope {kx['loglog_slope']:.2f}), "
                          f"discrete {yn(kern_ok[1])} (slope {kz['loglog_slope']:.2f})"}
sdx = next(r for r in fit["six_sizes"] if r["n"] == 1000 and r["term"] == "x")["sd"]
sdz = next(r for r in fit["six_sizes"] if r["n"] == 1000 and r["term"] == "z")["sd"]
r2x, r2z = row(t1, "x", "intercept")["r2"], row(t1, "z", "intercept")["r2"]
claims["c4"] = {"result": "holds" if r2x > r2z and sdz > sdx else "partly" if r2x > r2z or sdz > sdx else "fails",
                "detail": f"R² {r2x:.3f} and {r2z:.3f}; SD of the estimates at n = 1000 {sdx:.3f} and {sdz:.3f}"}
claims["c5"] = {"result": "holds" if sk[100] > sk[1000] and rho_sk < 0 and p_sk < 0.05 else "partly" if sk[100] > sk[1000] else "fails",
                "detail": f"skewness {sk[100]:.2f} at n = 100, {sk[1000]:.2f} at n = 1000; Spearman's rho {rho_sk:.2f} (p {p_sk:.3f})"}
med_gap = {n: abs(np.median(ests[n]) - pop_glm["x"]) for n in (100, 1000)}
ok6 = [med_gap[1000] < med_gap[100], osh[1000] < osh[100]]
claims["c6"] = {"result": "holds" if all(ok6) else "partly" if any(ok6) else "fails",
                "detail": f"median minus our population's coefficient {med_gap[100]:.3f} at n = 100, {med_gap[1000]:.3f} at n = 1000; "
                          f"share beyond the whiskers {osh[100]:.3f} and {osh[1000]:.3f}"}
cvx, cvz = cv_size("x"), cv_size("z")
cvx5, cvz5 = cv_size("x", 0.2), cv_size("z", 0.2)  # sensitivity: a fifth in place of a quarter
c7_ok = lambda a_, b_: a_ is not None and (b_ is None or b_ > a_)  # noqa: E731
claims["c7"] = {"result": "holds" if c7_ok(cvx, cvz) else "fails",
                "detail": f"smallest n with SD of the estimates at most a quarter of the coefficient: continuous {cvx}, "
                          f"discrete {cvz if cvz else 'beyond 1500'}; at a fifth: continuous {cvx5 if cvx5 else 'beyond 1500'}, "
                          f"discrete {cvz5 if cvz5 else 'beyond 1500'} (holds at a fifth: {yn(c7_ok(cvx5, cvz5))})"}
or_ok = [math.exp(b0x + b1x / 100) > math.exp(b0x) > 1, math.exp(b0z + b1z / 100) < math.exp(b0z) < 1]
claims["c8"] = {"result": "holds" if signs and all(every) and all(or_ok) else "partly" if signs else "fails",
                "detail": claims["c1"]["detail"] + f"; odds ratios at n = 100 away from one: {yn(or_ok[0])} and {yn(or_ok[1])}"}

# c9, Fig. 1's caption: the deviance of the mean from the population value is the bias b1/n. It holds
# when, for both exposures, the fitted curve's slope points away from zero (|t| > 2) and its
# intercept, the limit of the means, equals our population's coefficient within 2 SE: then the whole
# deviance is the n-dependent term.
dev = {}
for term in ("x", "z"):
    b0r, b1r = row(t1, term, "intercept"), row(t1, term, "inv_n")
    k0 = (b0r["estimate"] - pop_glm[term]) / b0r["se"]
    away_ok = b1r["t"] * (1 if pop_glm[term] > 0 else -1) > 2
    dev[term] = {"intercept_minus_population_in_se": k0, "slope_t": b1r["t"], "slope_away": away_ok,
                 "intercept_at_population": abs(k0) <= 2}
ok9 = [dev[t]["slope_away"] and dev[t]["intercept_at_population"] for t in ("x", "z")]
claims["c9"] = {"result": "holds" if all(ok9) else "partly" if any(dev[t]["slope_away"] or dev[t]["intercept_at_population"] for t in ("x", "z")) else "fails",
                "detail": "; ".join(f"{NAMES[t]}: slope t {dev[t]['slope_t']:.1f}, intercept {row(t1, t, 'intercept')['estimate']:.4f} is "
                                    f"{dev[t]['intercept_minus_population_in_se']:+.1f} SE from our population's coefficient {pop_glm[t]:.4f}"
                                    for t in ("x", "z"))}
tables["fig1_caption_deviance"] = dev
# c10, Discussion: the bias is much lower than the standard error of the estimate in a single study.
# Holds when the fitted bias |b1|/n is at most half the SD of the estimates at each of Fig. 2's six
# sizes, for both exposures.
ratio = {}
for term in ("x", "z"):
    b1v = row(t1, term, "inv_n")["estimate"]
    ratio[NAMES[term]] = {str(n): abs(b1v) / n / next(r for r in fit["six_sizes"] if r["n"] == n and r["term"] == term)["sd"]
                          for n in SIZES}
worst = {k: max(v.values()) for k, v in ratio.items()}
claims["c10"] = {"result": "holds" if max(worst.values()) <= 0.5 else "partly" if min(worst.values()) <= 0.5 else "fails",
                 "detail": "largest |b1|/n over the SD of the estimates at n = 100 to 1000: "
                           + "; ".join(f"{k} {v:.2f}" for k, v in worst.items())
                           + f" (continuous {ratio['continuous']['100']:.2f} at n = 100, {ratio['continuous']['1000']:.2f} at n = 1000)"
                           + f"; at most a third in place of half: holds {yn(max(worst.values()) <= 1 / 3)}"}
tables["bias_against_sd"] = ratio

(out / "tables.json").write_text(json.dumps(tables, indent=1, ensure_ascii=False) + "\n")
doc = {"items": items, "claims": claims, "item_list": [{"key": k.replace(".", "_"), **v} for k, v in items.items()]}
(out / "comparison.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
for k, v in items.items():
    if v["method"] == "pixels":
        p = v["pixels"]
        print(f"{k}: {p['published_near_ours']:.4f} / {p['ours_near_published']:.4f}  controls max {max(c['score'] for c in p['controls']):.4f}")
    elif v["method"] == "values":
        f = v["values"]["fields"]
        print(f"{k}: " + "; ".join(f"{x['expected']} vs {x['observed']}" for x in f))
    else:
        print(f"{k}: {v['check']['passed']} {v['check']['detail'][:150]}")
for k, v in claims.items():
    print(k, v["result"], v["detail"])
