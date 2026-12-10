#!/usr/bin/env python3
"""Figs 3-6 and the evaluation numbers of the text, from our predictions.

Residue level (Figs 3, 4): recall-precision of the local and gated SPCH-SVM over the C and H
residues of the LOO set (Fig. 3) and of the five CV folds pooled (Fig. 4); AURPC and AUC with its
Wilcoxon-Mann-Whitney (Hanley-McNeil) standard error. D and E AUCs from the SPCHDE-SVM.

Protein level (Figs 5, 6): a chain's score is its third-highest gated probability (it is called
zinc-binding at threshold t when at least three residues exceed t). (a) all chains; (b) positives
are the zinc chains with a site of the given type, negatives all non-zinc chains; (c) Zn3 with
SPCH against SPCHDE.

Curves are compared with the published ones read from the PDF (extract_published_curves.py) in two
ways. As values: for each series, the interpolated precision at recall 0.1, 0.2, ..., 0.9 and the
area under the curve as drawn, ours against the published series of the same name, within
VALUE_TOL. As pixels (the check of the drawing): each series of ours and its own published series
are drawn as 2 px lines on the 600 dpi grid of the published axes box and scored both ways within
2 px; the panel's score is that of its worst series, so a curve of ours is never credited for
lying on another published series. Controls are scored the same way.

Usage: evaluate.py PRED_DIR SITES_TSV PUBLISHED_CURVES_JSON PAPER_PDF OUT_DIR
"""
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

import pixels
import spsvm

DPI = 600
RNG_SEED = 1
BOOTSTRAP = 1000  # draws of chains for the spread of the protein-level area changes (c12)
BOOTSTRAP_SEED = 7


def read_pred(path):
    rows = list(csv.DictReader(open(path), delimiter="\t"))
    for r in rows:
        r["label"] = int(r["label"])
        for k in ("p_local", "p_semipattern", "p_gated"):
            r[k] = float(r[k])
    return rows


def chain_types(sites_tsv):
    t = defaultdict(set)
    for r in csv.DictReader(open(sites_tsv), delimiter="\t"):
        t[r["chain"]].add(r["type"])
    return t


def residue_metrics(rows, score):
    s = [r[score] for r in rows]
    y = [r["label"] for r in rows]
    auc, se = spsvm.auc_with_se(s, y)
    return {"aurpc_ap": spsvm.aurpc(s, y, "average_precision"), "aurpc_trapezoid": spsvm.aurpc(s, y, "trapezoid"),
            "auc": auc, "auc_se": se, "n": len(y), "positives": int(sum(y))}


def delong(rows, score_a, score_b):
    """Paired DeLong test of two AUCs on the same residues (DeLong et al. 1988).

    Returns (auc_a, auc_b, z, two-sided p) for the difference auc_b - auc_a."""
    from scipy.stats import norm

    y = np.array([r["label"] for r in rows])
    s = np.array([[r[score_a] for r in rows], [r[score_b] for r in rows]], dtype=float)
    pos, neg = s[:, y == 1], s[:, y == 0]
    m, n = pos.shape[1], neg.shape[1]

    def placements(x, ref):  # share of ref below x, ties half
        srt = np.sort(ref)
        return (np.searchsorted(srt, x, "left") + np.searchsorted(srt, x, "right")) / (2.0 * len(ref))

    v10 = np.array([placements(pos[k], neg[k]) for k in range(2)])        # per positive
    v01 = np.array([1 - placements(neg[k], pos[k]) for k in range(2)])    # per negative
    auc = v10.mean(axis=1)
    cov = np.cov(v10) / m + np.cov(v01) / n
    var = cov[0, 0] + cov[1, 1] - 2 * cov[0, 1]
    z = (auc[1] - auc[0]) / math.sqrt(var)
    return float(auc[0]), float(auc[1]), float(z), float(2 * norm.sf(abs(z)))


def residue_curve(rows, score):
    r, p = spsvm.pr_curve([x[score] for x in rows], [x["label"] for x in rows])
    return np.c_[r, p]


def protein_data(rows):
    probs = defaultdict(dict)
    labels = defaultdict(int)
    for r in rows:
        probs[r["chain"]][int(r["pos"])] = {"gated": r["p_gated"]}
        labels[r["chain"]] |= r["label"]
    return spsvm.protein_scores(probs), dict(labels)


def area_of(scores, labels):
    """Area under the protein-level recall-precision curve (trapezoid over the points, as protein_curve's areas)."""
    if labels.sum() == 0:
        return 0.0
    r, p = spsvm.pr_curve(scores, labels)
    return float(np.trapezoid(p, r)) if len(r) > 1 else 0.0


def protein_curve(scores, labels, keep=None):
    names = [n for n in sorted(labels) if keep is None or keep(n)]
    r, p = spsvm.pr_curve([scores[n] for n in names], [labels[n] for n in names])
    return np.c_[r, p]


# ----------------------------------------------------------------------------- drawing and scoring

def box_px(box):
    x0, y0, x1, y1 = box
    return int(round((x1 - x0) * DPI / 72)), int(round((y1 - y0) * DPI / 72))


def to_px(curve, axes, size):
    (xlo, xhi), (ylo, yhi) = axes["x"], axes["y"]
    w, h = size
    c = np.asarray(curve, dtype=float)
    return np.c_[(c[:, 0] - xlo) / (xhi - xlo) * (w - 1), (yhi - c[:, 1]) / (yhi - ylo) * (h - 1)]


def mask_of(curves, axes, size):
    m = np.zeros((size[1], size[0]), bool)
    for c in curves:
        m |= pixels.line_mask((size[1], size[0]), to_px(c, axes, size), width=2)
    return m


def step_curve(c):
    """The curve as gnuplot draws it from the points: straight lines between them."""
    return np.asarray(c)


def scale_precision(c, f):
    c = np.array(c, dtype=float)
    c[:, 1] = np.clip(c[:, 1] * f, 0, 1)
    return c


def draw_figure(fig, panels, ours, published, pdf, out):
    """fig*_ours.png and fig*_overlay.png at the published 600 dpi frame (pdf_figure.py); returns the
    number of our curve points outside the published axis limits, per panel."""
    import pdf_figure

    img, overlay, outside = pdf_figure.draw(pdf, fig, {f"{fig}.{p}": ours[f"{fig}.{p}"] for p in panels}, published)
    img.save(out / f"{fig}_ours.png")
    overlay.save(out / f"{fig}_overlay.png")
    return outside


def score_panel(key, ours_curves, published, controls):
    """Pixel score of a panel, series by series: each series of ours (a dict, name -> curve) against
    the published series of the same name, both ways within 2 px. The panel's two shares are the
    smallest over its series, so its score is that of its worst series. Each control is a
    (name, kind, {series name: curve}) scored the same way."""
    pub = published[key]
    size = box_px(pub["box"])
    pub_masks = {n: mask_of([np.array(s["points"])], pub["axes"], size) for n, s in pub["series"].items()}

    def per_series(curves):
        return {n: pixels.two_way(pub_masks[n], mask_of([c], pub["axes"], size)) for n, c in curves.items()}

    def panel(ps):
        pno = min(v["published_near_ours"] for v in ps.values())
        onp = min(v["ours_near_published"] for v in ps.values())
        return pno, onp, min(pno, onp)

    ps = per_series(ours_curves)
    pno, onp, s = panel(ps)
    # The earlier pooled score (all published series in one mask, all of ours in another), kept to show what it hid.
    pooled = pixels.score(mask_of([np.array(x["points"]) for x in pub["series"].values()], pub["axes"], size),
                          mask_of(list(ours_curves.values()), pub["axes"], size))[0]
    ctl = [{"name": name, "kind": kind, "score": round(panel(per_series(curves))[2], 4)} for name, kind, curves in controls]
    return {"tolerance_px": pixels.TOL_PX, "dpi": DPI, "published_near_ours": round(pno, 4),
            "ours_near_published": round(onp, 4), "score": round(s, 4), "pooled_score": round(pooled, 4),
            "per_series": {n: {k: round(v, 4) for k, v in x.items()} for n, x in ps.items()}, "controls": ctl}


RECALL_LEVELS = np.arange(1, 100) / 100  # 0.01 .. 0.99


def interpolated_precision(curve, levels=RECALL_LEVELS):
    """Interpolated precision at each recall level: the highest precision at that recall or above."""
    c = np.asarray(curve, dtype=float)
    return np.array([c[c[:, 0] >= r - 1e-9, 1].max() if (c[:, 0] >= r - 1e-9).any() else 0.0 for r in levels])


def dominance(gated, local):
    """Where the gated curve falls below the local one, at the 99 recall levels 0.01 .. 0.99."""
    g, l = interpolated_precision(gated), interpolated_precision(local)
    below = [round(float(r), 2) for r, a, b in zip(RECALL_LEVELS, g, l) if a < b - 1e-9]
    return {"levels": len(RECALL_LEVELS), "gated_below_local": len(below), "recall_levels_below": below,
            "largest_shortfall": round(float(max(0.0, (l - g).max())), 4)}


def published_area(curve):
    """Area under a published curve as drawn: its upper envelope, extended to recall 0."""
    c = np.asarray(curve)
    g = np.linspace(0, 1, 4001)
    env = [c[c[:, 0] >= x, 1].max() if (c[:, 0] >= x).any() else 0.0 for x in g]
    return float(np.trapezoid(env, g))


# Values comparison of a panel: interpolated precision at these recall levels and the area under each
# series, ours against the published series of the same name. VALUE_TOL is 0.02 in data units, twice
# the largest tick-label residual of the axis calibration of these panels (0.0115,
# published_curves.json): a field misses only when the gap is larger than the extraction can resolve.
VALUE_RECALLS = np.round(np.arange(1, 10) / 10, 1)
VALUE_TOL = 0.02


def values_fields(key, ours, published):
    fields = []
    for name, c in ours.items():
        pub = np.asarray(published[key]["series"][name]["points"], dtype=float)
        pi, oi = interpolated_precision(pub, VALUE_RECALLS), interpolated_precision(c, VALUE_RECALLS)
        for r, a, b in zip(VALUE_RECALLS, pi, oi):
            fields.append({"name": f"{name}: precision at recall {r:.1f}", "expected": round(float(a), 3), "observed": round(float(b), 3)})
        fields.append({"name": f"{name}: area under the curve", "expected": round(published_area(pub), 3), "observed": round(published_area(c), 3)})
    within = lambda tol: int(sum(abs(f["expected"] - f["observed"]) <= tol + 1e-12 for f in fields))
    return {"fields": fields, "tolerance": {"abs": VALUE_TOL}, "matched": within(VALUE_TOL), "n": len(fields),
            "matched_at": {"0.01": within(0.01), "0.03": within(0.03), "0.05": within(0.05)}}


def main(pred, sites_tsv, pub_json, pdf, out):
    pred, out = Path(pred), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    published = json.load(open(pub_json))
    types = chain_types(sites_tsv)
    rng = np.random.default_rng(RNG_SEED)
    res = {"residue": {}, "protein": {}, "published_curve_area": {}, "panels": {}}
    yn = lambda b: "yes" if b else "no"
    rows = {(v, s): read_pred(pred / f"{s}_{v}.tsv") for v in ("CH", "CHDE") for s in ("loo", "cv")}

    curves = {}
    for s, fig in (("loo", "fig3"), ("cv", "fig4")):
        R = rows[("CH", s)]
        sub = {"a": R, "b": [r for r in R if r["aa"] == "C"], "c": [r for r in R if r["aa"] == "H"]}
        for p, rr in sub.items():
            res["residue"][f"CH_{s}_{p}"] = {"local": residue_metrics(rr, "p_local"), "gated": residue_metrics(rr, "p_gated")}
            curves[f"{fig}.{p}"] = {"Local": residue_curve(rr, "p_local"), "Gated": residue_curve(rr, "p_gated")}
        D = rows[("CHDE", s)]
        for aa in "DE":
            rr = [r for r in D if r["aa"] == aa]
            res["residue"][f"CHDE_{s}_{aa}"] = {"gated": residue_metrics(rr, "p_gated"), "local": residue_metrics(rr, "p_local")}
        res["residue"][f"CHDE_{s}_all"] = {"gated": residue_metrics(D, "p_gated"), "local": residue_metrics(D, "p_local")}

    for s, fig in (("loo", "fig5"), ("cv", "fig6")):
        sc, lab = protein_data(rows[("CH", s)])
        scd, labd = protein_data(rows[("CHDE", s)])
        curves[f"{fig}.a"] = {"All": protein_curve(sc, lab)}
        curves[f"{fig}.b"] = {}
        for t in ("Zn4", "Zn3", "Zn2", "Zn1"):
            keep = lambda n, t=t: lab[n] == 0 or t in types.get(n, ())
            curves[f"{fig}.b"][t] = protein_curve(sc, lab, keep)
            res["protein"][f"{s}_{t}_chains"] = int(sum(1 for n in lab if lab[n] and t in types.get(n, ())))
        keep3 = lambda n: lab.get(n, 0) == 0 or "Zn3" in types.get(n, ())
        keep3d = lambda n: labd.get(n, 0) == 0 or "Zn3" in types.get(n, ())
        curves[f"{fig}.c"] = {"CH Zn3": protein_curve(sc, lab, keep3), "CHDE Zn3": protein_curve(scd, labd, keep3d)}
        for k in ("a", "b", "c"):
            for name, c in curves[f"{fig}.{k}"].items():
                res["protein"][f"{fig}.{k}.{name}.area"] = float(np.trapezoid(c[:, 1], c[:, 0])) if len(c) > 1 else 0.0  # recall rises along c
        res["protein"][f"{s}_chains"] = len(lab)
        res["protein"][f"{s}_zinc_chains"] = int(sum(lab.values()))
        # SPCHDE against SPCH on every protein-level curve, not only Zn3 ("the only difference ... is an
        # improvement in the performances for the Zn3 binding sites"): area of each curve, both models.
        diff = {}
        for t in ("All", "Zn4", "Zn3", "Zn2", "Zn1"):
            areas = []
            for sc_, lab_ in ((sc, lab), (scd, labd)):
                keep = None if t == "All" else (lambda n, t=t, lab_=lab_: lab_.get(n, 0) == 0 or t in types.get(n, ()))
                c = protein_curve(sc_, lab_, keep)
                areas.append(float(np.trapezoid(c[:, 1], c[:, 0])) if len(c) > 1 else 0.0)
            diff[t] = {"ch": round(areas[0], 4), "chde": round(areas[1], 4), "change": round(areas[1] - areas[0], 4)}
        # The spread of these changes: chains drawn with replacement (BOOTSTRAP draws, fixed seed), both
        # models scored on the same draw, so the change of each area has a bootstrap standard deviation.
        names = sorted(set(lab) | set(labd))
        y_ch = np.array([lab.get(n, 0) for n in names])
        y_chde = np.array([labd.get(n, 0) for n in names])
        s_ch = np.array([sc.get(n, 0.0) for n in names])
        s_chde = np.array([scd.get(n, 0.0) for n in names])
        tmask = {t: np.array([t == "All" or t in types.get(n, ()) for n in names]) for t in ("All", "Zn4", "Zn3", "Zn2", "Zn1")}
        brng = np.random.default_rng(BOOTSTRAP_SEED)
        draws = {t: [] for t in tmask}
        for _ in range(BOOTSTRAP):
            idx = brng.integers(0, len(names), len(names))
            for t, tm in tmask.items():
                a = []
                for sc_, y_ in ((s_ch, y_ch), (s_chde, y_chde)):
                    keep = idx[(y_[idx] == 0) | tm[idx]]
                    a.append(area_of(sc_[keep], y_[keep]))
                draws[t].append(a[1] - a[0])
        for t in diff:
            v = np.array(draws[t])
            diff[t]["bootstrap_sd"] = round(float(v.std(ddof=1)), 4)
            diff[t]["bootstrap_95"] = [round(float(np.percentile(v, 2.5)), 4), round(float(np.percentile(v, 97.5)), 4)]
        diff["_bootstrap"] = {"draws": BOOTSTRAP, "seed": BOOTSTRAP_SEED, "chains": len(names)}
        # Is each other curve's change beyond the Zn3 gain by more than the two changes' spread?
        z3 = diff["Zn3"]
        diff["_beyond_zn3_gain"] = {t: yn(abs(diff[t]["change"]) - z3["change"] > 2 * math.hypot(diff[t]["bootstrap_sd"], z3["bootstrap_sd"]))
                                    for t in ("All", "Zn4", "Zn2", "Zn1")}
        res.setdefault("chde_vs_ch_protein", {})[s] = diff
        # Zinc chains (a site in our Table 1 analysis) with no binding C or H among their candidates: the
        # SPCH-SVM cannot call them, and our curves count them as negatives. Each panel again without them.
        silent = sorted(n for n in lab if lab[n] == 0 and types.get(n))
        silent_d = sorted(n for n in labd if labd[n] == 0 and types.get(n))
        out_ = lambda n: n not in silent
        alt = {"a": {"All": protein_curve(sc, lab, out_)},
               "b": {t: protein_curve(sc, lab, lambda n, t=t: out_(n) and (lab[n] == 0 or t in types.get(n, ()))) for t in ("Zn4", "Zn3", "Zn2", "Zn1")},
               "c": {"CH Zn3": protein_curve(sc, lab, lambda n: out_(n) and (lab[n] == 0 or "Zn3" in types.get(n, ()))),
                     "CHDE Zn3": protein_curve(scd, labd, lambda n: n not in silent_d and (labd[n] == 0 or "Zn3" in types.get(n, ())))}}
        for k, cs in alt.items():
            v = values_fields(f"{fig}.{k}", cs, published)
            res.setdefault("protein_hypotheses", {})[f"{fig}.{k}"] = {
                "hypothesis": "without the zinc chains that have no binding C or H (counted as negatives in our curves)",
                "chains_left_out": len(silent), "chains_left_out_chde": len(silent_d),
                "values_matched": v["matched"], "values_fields": v["n"],
                "score": score_panel(f"{fig}.{k}", cs, published, [])["score"]}

    for k, v in published.items():
        res["published_curve_area"][k] = {n: round(published_area(s["points"]), 4) for n, s in v["series"].items()}
    for k, v in curves.items():
        res.setdefault("our_curve_area", {})[k] = {n: round(published_area(c), 4) for n, c in v.items()}

    # The text's comparisons, computed on our run ("yes"/"no").
    claims = {}
    for s_ in ("loo", "cv"):
        m = res["residue"][f"CH_{s_}_a"]
        claims[f"{s_}_gated_aurpc_above_local"] = yn(m["gated"]["aurpc_ap"] > m["local"]["aurpc_ap"])
        claims[f"{s_}_gated_auc_above_local"] = yn(m["gated"]["auc"] > m["local"]["auc"])
        # The two AUCs further apart than the sum of their standard errors (a description), and the
        # paired DeLong test on the same residues at the 0.05 level (the significance call).
        claims[f"{s_}_auc_difference_significant"] = yn(m["gated"]["auc"] - m["local"]["auc"] > m["gated"]["auc_se"] + m["local"]["auc_se"])
        R = rows[("CH", s_)]
        al, ag, z, pval = delong(R, "p_local", "p_gated")
        res.setdefault("delong", {})[s_] = {"auc_local": round(al, 4), "auc_gated": round(ag, 4), "z": round(z, 2), "p": pval}
        claims[f"{s_}_delong_gated_above_local_significant"] = yn(ag > al and pval < 0.05)
        # "Zinc-binding residues can be predicted": the gated AUC's 95% interval above chance.
        claims[f"{s_}_gated_auc_above_chance"] = yn(m["gated"]["auc"] - 1.96 * m["gated"]["auc_se"] > 0.5)
        for aa in "CH":
            k = "b" if aa == "C" else "c"
            mm = res["residue"][f"CH_{s_}_{k}"]
            claims[f"{s_}_gated_above_local_on_{aa}"] = yn(mm["gated"]["aurpc_ap"] > mm["local"]["aurpc_ap"])
            claims[f"{s_}_gated_auc_above_local_on_{aa}"] = yn(mm["gated"]["auc"] > mm["local"]["auc"])
        # "Consistently outperforms": the gated curve at or above the local one at every recall level.
        fig_r = "fig3" if s_ == "loo" else "fig4"
        for p in "abc":
            d = dominance(curves[f"{fig_r}.{p}"]["Gated"], curves[f"{fig_r}.{p}"]["Local"])
            res.setdefault("dominance", {})[f"{fig_r}.{p}"] = d
            claims[f"{s_}_gated_at_or_above_local_at_every_recall_{p}"] = yn(d["gated_below_local"] == 0)
            # The every-level reading fails on the published curves themselves (text_arithmetic.py), so c2
            # tests the reading the published curves pass: nowhere more than VALUE_TOL below the local curve.
            claims[f"{s_}_gated_not_below_local_by_more_than_tol_{p}"] = yn(d["largest_shortfall"] <= VALUE_TOL)
        claims[f"{s_}_cysteines_better_than_histidines"] = yn(res["residue"][f"CH_{s_}_b"]["gated"]["aurpc_ap"] > res["residue"][f"CH_{s_}_c"]["gated"]["aurpc_ap"])
        fig = "fig5" if s_ == "loo" else "fig6"
        areas = {t: res["protein"][f"{fig}.b.{t}.area"] for t in ("Zn4", "Zn3", "Zn2", "Zn1")}
        claims[f"{s_}_zn4_easiest"] = yn(max(areas, key=areas.get) == "Zn4")
        claims[f"{s_}_chde_better_on_zn3"] = yn(res["protein"][f"{fig}.c.CHDE Zn3.area"] > res["protein"][f"{fig}.c.CH Zn3.area"])
        # "The only difference": the Zn3 gain is positive and larger than the change, either way, of the
        # area of every other protein-level curve (all chains, Zn4, Zn2, Zn1).
        d = res["chde_vs_ch_protein"][s_]
        claims[f"{s_}_chde_differs_from_ch_only_on_zn3"] = yn(d["Zn3"]["change"] > 0 and all(abs(d[t]["change"]) < d["Zn3"]["change"] for t in ("All", "Zn4", "Zn2", "Zn1")))
        # "Global performances were almost unchanged" (SPCHDE against SPCH): the gated AUC and AURPC of the
        # SPCHDE-SVM over all its candidates (C, H, D, E) against those of the SPCH-SVM (C, H), and the same
        # on the C and H residues alone (the other reading, kept for the assumption's sensitivity).
        mc, md = res["residue"][f"CH_{s_}_a"]["gated"], res["residue"][f"CHDE_{s_}_all"]["gated"]
        Dch = [r for r in rows[("CHDE", s_)] if r["aa"] in "CH"]
        mdch = residue_metrics(Dch, "p_gated")
        res.setdefault("chde_vs_ch", {})[s_] = {
            "auc_ch": round(mc["auc"], 4), "auc_chde_all": round(md["auc"], 4), "auc_chde_on_ch": round(mdch["auc"], 4),
            "aurpc_ch": round(mc["aurpc_ap"], 4), "aurpc_chde_all": round(md["aurpc_ap"], 4), "aurpc_chde_on_ch": round(mdch["aurpc_ap"], 4)}
        claims[f"{s_}_chde_global_auc_within_0_01_of_ch"] = yn(abs(md["auc"] - mc["auc"]) <= 0.01)
        claims[f"{s_}_chde_global_aurpc_within_0_02_of_ch"] = yn(abs(md["aurpc_ap"] - mc["aurpc_ap"]) <= 0.02)
        for aa in "DE":
            m3 = res["residue"][f"CHDE_{s_}_{aa}"]["gated"]
            claims[f"{s_}_{aa}_better_than_random"] = yn(m3["auc"] - 2 * m3["auc_se"] > 0.5)
    res["claims"] = claims

    # Scores with controls. Wrong input: the other evaluation (CV curves on a LOO panel and back),
    # and labels shuffled within the set. Near miss: a grid around ours, recall and precision shifted
    # by -0.02 to +0.02 (steps of 0.01) and precision scaled by 0.95 to 1.05 (steps of 0.01).
    other = {"fig3": "fig4", "fig4": "fig3", "fig5": "fig6", "fig6": "fig5"}
    for key, ours in curves.items():
        fig, p = key.split(".")
        ctl = [(f"{other[fig].replace('fig', 'Fig. ')}{p} curves in place of these", "wrong_input", dict(curves[f"{other[fig]}.{p}"]))]
        shuffled = {}
        for n_, c in ours.items():
            prev = c[-1, 1]  # final precision = share of positives
            y = rng.permutation(np.r_[np.ones(int(round(prev * 1000))), np.zeros(1000 - int(round(prev * 1000)))])
            r_, p_ = spsvm.pr_curve(rng.random(len(y)), y)
            shuffled[n_] = np.c_[r_, p_]
        ctl.append(("random scores at the same share of positives", "wrong_input", shuffled))
        # Near misses on both sides, about 1-2% of the axis range (figure-scoring.md): a score of ours
        # that a near miss matches cannot tell our curve from a slightly wrong one.
        for axis, name in ((0, "recall"), (1, "precision")):
            for d in (-0.02, -0.01, 0.01, 0.02):
                shifted = {}
                for n_, c in ours.items():
                    c2 = np.array(c, dtype=float)
                    c2[:, axis] = np.clip(c2[:, axis] + d, 0, 1)
                    shifted[n_] = c2
                ctl.append((f"{name} shifted by {d:+.2f}", "near_miss", shifted))
        for f in (0.95, 0.96, 0.97, 0.98, 0.99, 1.01, 1.02, 1.03, 1.04, 1.05):
            ctl.append((f"precision x {f:.2f}", "near_miss", {n_: scale_precision(c, f) for n_, c in ours.items()}))
        res["panels"][key] = score_panel(key, ours, published, ctl)
        vals = values_fields(key, ours, published)
        # The values comparison gets the wrong inputs too: how many value fields a known-wrong set of
        # curves matches within the same tolerance. A count of ours that a wrong input reaches cannot
        # tell our curves from wrong ones.
        vals["controls"] = []
        for name, kind, cs in ctl:
            if kind == "wrong_input":
                v = values_fields(key, cs, published)
                vals["controls"].append({"name": name, "kind": kind, "matched": v["matched"], "n": v["n"]})
        res["panels"][key]["values"] = vals
        pan = res["panels"][key]
        wrong = max(vals["controls"], key=lambda c: c["matched"])
        pw = max((c for c in pan["controls"] if c["kind"] == "wrong_input"), key=lambda c: c["score"])
        pn = max((c for c in pan["controls"] if c["kind"] == "near_miss"), key=lambda c: c["score"])
        # The two rules of check_results.py applied to these numbers, for the prose of the cause (the item's
        # verdict is computed by check_results.py from the values alone; it has no rule for value controls).
        pixel_rule = ("differs" if pan["score"] <= pw["score"] else "inconclusive" if pan["score"] <= pn["score"] else "partly")
        pan["control_summary"] = {
            "values_matched": vals["matched"], "values_n": vals["n"],
            "values_best_wrong_input": wrong["matched"], "values_best_wrong_input_name": wrong["name"],
            "values_wrong_input_reaches_ours": yn(wrong["matched"] >= vals["matched"]),
            "values_vs_wrong_input": ("a wrong input matches as many value fields as ours" if wrong["matched"] == vals["matched"] else
                                      "a wrong input matches more value fields than ours" if wrong["matched"] > vals["matched"] else
                                      "ours matches more value fields than any wrong input"),
            "pixel_score": pan["score"], "pixel_best_wrong_input": pw["score"], "pixel_best_wrong_input_name": pw["name"],
            "pixel_best_near_miss": pn["score"], "pixel_best_near_miss_name": pn["name"], "pixel_rule": pixel_rule}

    # The same scores as a list with dot-free ids, for tools/check_results.py (whose paths split at dots).
    res["panel_list"] = [dict(id=k.replace(".", ""), **v) for k, v in res["panels"].items()]

    for fig, panels in (("fig3", "abc"), ("fig4", "abc"), ("fig5", "abc"), ("fig6", "abc")):
        outside = draw_figure(fig, panels, curves, published, pdf, out)
        for p in panels:
            k = f"{fig}.{p}"
            # Our picture is the published PDF figure with our curves drawn in it (pdf_figure.py).
            res["panels"][k]["layout"] = {"drawn_on_published": True, "points_outside_axes": outside[k],
                                          "axes": [{"axis": a, "published": published[k]["axes"][a], "ours": published[k]["axes"][a]} for a in ("x", "y")]}
    with open(out / "curves.json", "w") as f:
        json.dump({k: {n: np.round(c, 5).tolist() for n, c in v.items()} for k, v in curves.items()}, f)
    json.dump(res, open(out / "evaluation.json", "w"), indent=1)
    for k, v in res["residue"].items():
        print(k, {m: {kk: round(vv, 4) if isinstance(vv, float) else vv for kk, vv in x.items()} for m, x in v.items()})
    for k, v in res["panels"].items():
        print(k, v["score"], [(c["name"][:30], c["score"]) for c in v["controls"]])


if __name__ == "__main__":
    main(*sys.argv[1:6])
