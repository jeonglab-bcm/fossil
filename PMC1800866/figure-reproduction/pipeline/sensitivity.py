#!/usr/bin/env python3
"""Sensitivity of the residue-level and protein-level results to the choices the paper leaves open.

These are hypothesis tests for the causes in results.json, never agreement: each variant changes
one choice of ours, reruns the five-fold CV of both models on the paper's folds (and, for the
proteome examples, the model trained on all chains), and reports how far the numbers move.

Variants (one choice each):
  base          our run as committed (checks that this script reproduces it)
  class_weight  both SVMs with class weights inversely proportional to class size (LIBSVM -wi)
  info_unit     the information column of the descriptor divided by log2(20), so it runs 0-1 as
                the frequencies do (the paper does not give the descriptor's scale)
  entropy       the information column replaced by the Shannon entropy of the position's
                frequencies (the paper names "the entropy")
  A+B           two of these together (class_weight+entropy, class_weight+info_unit)
Every variant is also scored with Platt constants refitted to its own held-out CV margins (the
paper tuned its sigmoids by cross validation on its own profiles).

Usage:
  sensitivity.py cv SVM_DIR VARIANT HUMAN_PROFILES_NPZ SAMPLE_TSV SITES_TSV PUBLISHED_CURVES OUT_JSON
  sensitivity.py summarize LOO_DIR OUT_JSON VARIANT_JSON...
"""
import csv
import json
import math
import sys
from collections import defaultdict
from functools import partial
from pathlib import Path

import numpy as np
import spsvm
import spsvm.core

import evaluate
import scan_proteome

PAPER = {"loo": {"local AURPC": 0.590, "gated AURPC": 0.633, "local AUC": 0.895, "gated AUC": 0.914},
         "cv": {"local AURPC": 0.428, "gated AURPC": 0.500, "local AUC": 0.867, "gated AUC": 0.890,
                "D AUC": 0.73, "E AUC": 0.65},
         "fig8": [0.90, 0.98, 0.67, 0.82], "fig9": [0.99, 0.99, 0.99, 0.99], "proteome": 2833}


def descriptor_fn(variant):
    def info_unit(p):
        d = spsvm.descriptors(p)
        d[:, 20] /= math.log2(20)
        return d

    def entropy(p):
        d = spsvm.descriptors(p)
        f = p.frequencies / np.maximum(p.frequencies.sum(axis=1, keepdims=True), 1e-12)
        with np.errstate(divide="ignore", invalid="ignore"):
            d[:, 20] = -np.nansum(np.where(f > 0, f * np.log2(f), 0.0), axis=1)
        return d

    fns = {"info_unit": info_unit, "entropy": entropy}
    chosen = [fns[v] for v in variant.split("+") if v in fns]
    return chosen[0] if chosen else spsvm.descriptors


def gated_from(rows, params):
    """Gated probability of each row from its stored margins (Eq. 2; the best semi-pattern margin
    gives the largest semi-pattern probability, as the sigmoid rises)."""
    pl, ps = params["local"], params["semipattern"]
    out = []
    for r in rows:
        p = float(spsvm.platt(float(r["local_margin"]), pl["A"], pl["B"]))
        q = 0.0 if r["sp_margin"] in ("", None) else float(spsvm.platt(float(r["sp_margin"]), ps["A"], ps["B"]))
        out.append(dict(r, label=int(r["label"]), p_local=p, p_semipattern=q, p_gated=q + (1 - q) * p))
    return out


def metrics(rows_ch, rows_chde, types, published):
    m = {}
    a = evaluate.residue_metrics(rows_ch, "p_local"), evaluate.residue_metrics(rows_ch, "p_gated")
    m["local AURPC"], m["gated AURPC"] = a[0]["aurpc_ap"], a[1]["aurpc_ap"]
    m["local AUC"], m["gated AUC"] = a[0]["auc"], a[1]["auc"]
    for aa in "CH":
        rr = [r for r in rows_ch if r["aa"] == aa]
        m[f"{aa} local AURPC"] = evaluate.residue_metrics(rr, "p_local")["aurpc_ap"]
        m[f"{aa} gated AURPC"] = evaluate.residue_metrics(rr, "p_gated")["aurpc_ap"]
    if rows_chde is not None:
        for aa in "DE":
            m[f"{aa} AUC"] = evaluate.residue_metrics([r for r in rows_chde if r["aa"] == aa], "p_gated")["auc"]
    sc, lab = evaluate.protein_data(rows_ch)
    c = evaluate.protein_curve(sc, lab)
    m["protein All area"] = float(np.trapezoid(c[:, 1], c[:, 0]))
    for t in ("Zn4", "Zn3", "Zn2", "Zn1"):
        c = evaluate.protein_curve(sc, lab, lambda n, t=t: lab[n] == 0 or t in types.get(n, ()))
        m[f"protein {t} area"] = float(np.trapezoid(c[:, 1], c[:, 0]))
    # Pixel score of the CV panels (Fig. 4a-c residue level, Fig. 6a-c protein level) with this variant.
    sub = {"a": rows_ch, "b": [r for r in rows_ch if r["aa"] == "C"], "c": [r for r in rows_ch if r["aa"] == "H"]}
    for p, rr in sub.items():
        curves = {"Local": evaluate.residue_curve(rr, "p_local"), "Gated": evaluate.residue_curve(rr, "p_gated")}
        m[f"fig4.{p} score"] = evaluate.score_panel(f"fig4.{p}", curves, published, [])["score"]
    m["fig6.a score"] = evaluate.score_panel("fig6.a", {"All": evaluate.protein_curve(sc, lab)}, published, [])["score"]
    # Fig. 6b (by site type) and Fig. 6c (Zn3, SPCH against SPCHDE), as evaluate.py draws them.
    by_type = {t: evaluate.protein_curve(sc, lab, lambda n, t=t: lab[n] == 0 or t in types.get(n, ())) for t in ("Zn4", "Zn3", "Zn2", "Zn1")}
    m["fig6.b score"] = evaluate.score_panel("fig6.b", by_type, published, [])["score"]
    if rows_chde is not None:
        scd, labd = evaluate.protein_data(rows_chde)
        zn3 = {"CH Zn3": evaluate.protein_curve(sc, lab, lambda n: lab.get(n, 0) == 0 or "Zn3" in types.get(n, ())),
               "CHDE Zn3": evaluate.protein_curve(scd, labd, lambda n: labd.get(n, 0) == 0 or "Zn3" in types.get(n, ()))}
        m["fig6.c score"] = evaluate.score_panel("fig6.c", zn3, published, [])["score"]
    return {k: round(v, 4) for k, v in m.items()}


def run_cv(svm_dir, variant, human_npz, sample_tsv, sites_tsv, pub_json, out_json):
    if "class_weight" in variant.split("+"):
        spsvm.core.SVC = partial(spsvm.core.SVC, class_weight="balanced")
    desc = descriptor_fn(variant)
    profiles = spsvm.read_profiles(Path(svm_dir) / "profiles.npz")
    types = evaluate.chain_types(sites_tsv)
    published = json.load(open(pub_json))
    res = {"variant": variant}
    rows = {}
    refit = {}
    full_ch = None
    for v in ("CH", "CHDE"):
        cands, folds = defaultdict(dict), {}
        for r in csv.DictReader(open(Path(svm_dir) / "candidates.tsv"), delimiter="\t"):
            if r["variant"] == v and r["set"] == "cv":
                cands[r["chain"]][int(r["pos"])] = int(r["label"])
                folds[r["chain"]] = r["fold"]
        chains = {c: spsvm.Chain(c, profiles[c].sequence, desc(profiles[c]), cands[c]) for c in sorted(cands)}
        out, lm, ly, sm, sy = [], [], [], [], []
        for k in "01234":
            model = spsvm.SPSVM(v).fit([c for n, c in chains.items() if folds[n] != k])
            for n, c in chains.items():
                if folds[n] != k:
                    continue
                loc, sp = model.margins(c)
                best = {}
                for (i, j), f in sp.items():
                    sm.append(f)
                    sy.append(1 if (c.candidates[i] and c.candidates[j]) else 0)
                    for p in (i, j):
                        best[p] = max(best.get(p, -math.inf), f)
                for p, f in loc.items():
                    lm.append(f)
                    ly.append(c.candidates[p])
                    out.append({"chain": n, "pos": p, "aa": c.sequence[p], "label": c.candidates[p],
                                "local_margin": f, "sp_margin": best.get(p, "")})
        la, lb = spsvm.fit_platt(lm, ly)
        sa, sb = spsvm.fit_platt(sm, sy)
        params = spsvm.PAPER_PARAMS[v]
        refit[v] = {"local": dict(params["local"], A=la, B=lb), "semipattern": dict(params["semipattern"], A=sa, B=sb)}
        rows[v] = out
        if v == "CH":
            full_ch = spsvm.SPSVM("CH").fit(list(chains.values()))
    paper_p = {v: spsvm.PAPER_PARAMS[v] for v in rows}
    res["platt_refit"] = {v: {"local": [round(refit[v]["local"]["A"], 4), round(refit[v]["local"]["B"], 4)],
                              "semipattern": [round(refit[v]["semipattern"]["A"], 4), round(refit[v]["semipattern"]["B"], 4)]}
                          for v in rows}
    res["cv"] = metrics(gated_from(rows["CH"], paper_p["CH"]), gated_from(rows["CHDE"], paper_p["CHDE"]), types, published)
    res["cv_platt_refit"] = metrics(gated_from(rows["CH"], refit["CH"]), gated_from(rows["CHDE"], refit["CHDE"]), types, published)

    # Figs 8 and 9, the USP and ADAM-TS examples and the proteome estimate, from the model trained
    # on all chains with this variant (paper Platt constants, then the refitted ones).
    human = spsvm.read_profiles(human_npz)
    sample = list(csv.DictReader(open(sample_tsv), delimiter="\t"))
    spsvm.core.descriptors = desc  # chain_from_profile builds the human proteins' descriptors with it
    for name, params in (("proteome", spsvm.PAPER_PARAMS["CH"]), ("proteome_platt_refit", refit["CH"])):
        r, _, _ = scan_proteome.scan(full_ch, params, human, sample)
        r.pop("_margins")
        res[name] = {"fig8": [r["fig8"][k]["ours"] for k in r["fig8"]], "fig9": [r["fig9"][k]["ours"] for k in r["fig9"]],
                     "fig8_called": bool(r["fig8_called"]), "estimated_zinc_proteins": r["proteome"]["estimated_zinc_proteins"],
                     "usp_four_of_four": r["usp"]["with_predicted_cx2cx43_50cx2c"],
                     "usp_three_of_four": r["usp"]["with_three_of_four_above_0.7"],
                     "adamts_first_two_above_0.7": r["adamts"]["first_two_h_above_0.7"],
                     "adamts_third_h_mean": r["adamts"]["third_h_mean"]}
    json.dump(res, open(out_json, "w"), indent=1)
    print(json.dumps(res))


def summarize(pred_dir, out_json, *variant_jsons):
    """Collect the variants, and score the committed leave-one-out predictions with the Platt
    constants refitted on the CV of our base run (the LOO itself is too slow to rerun here)."""
    variants = {}
    for p in variant_jsons:
        v = json.load(open(p))
        variants[v["variant"]] = v
    order = ["base", "class_weight", "info_unit", "entropy", "class_weight+entropy", "class_weight+info_unit"]
    variants = {k: variants[k] for k in sorted(variants, key=lambda k: (order.index(k) if k in order else len(order), k))}
    res = {"paper": PAPER, "variants": variants}
    if "base" in variants:
        refit = {}
        for v, c in variants["base"]["platt_refit"].items():
            params = spsvm.PAPER_PARAMS[v]
            refit[v] = {"local": dict(params["local"], A=c["local"][0], B=c["local"][1]),
                        "semipattern": dict(params["semipattern"], A=c["semipattern"][0], B=c["semipattern"][1])}
        loo = {v: list(csv.DictReader(open(Path(pred_dir) / f"loo_{v}.tsv"), delimiter="\t")) for v in ("CH", "CHDE")}
        out = {}
        for name, params in (("paper_platt", spsvm.PAPER_PARAMS), ("platt_refit", refit)):
            ch, chde = gated_from(loo["CH"], params["CH"]), gated_from(loo["CHDE"], params["CHDE"])
            m = {}
            for label, rr, s in (("local", ch, "p_local"), ("gated", ch, "p_gated")):
                x = evaluate.residue_metrics(rr, s)
                m[f"{label} AURPC"], m[f"{label} AUC"] = round(x["aurpc_ap"], 4), round(x["auc"], 4)
            for aa in "DE":
                m[f"{aa} AUC"] = round(evaluate.residue_metrics([r for r in chde if r["aa"] == aa], "p_gated")["auc"], 4)
            out[name] = m
        res["loo"] = out
    json.dump(res, open(out_json, "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    {"cv": run_cv, "summarize": summarize}[cmd](*a)
