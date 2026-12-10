#!/usr/bin/env python3
"""Human proteome scan on our sample (sample_proteome.py), Figs 8 and 9 and the text's examples.

The SPCH-SVM is trained on the full data set (all chains of the five CV folds) with the paper's
parameters. Candidates in a human protein are its C and H residues whose profile relative weight
is at least 0.015 (the paper's filter on the training residues). A protein is zinc-binding when at
least three residues have gated probability above 0.7.

The proteome total is estimated from the stratified sample: sum over strata of the stratum size
times the share called in it, with a binomial standard error.

It also reads two structures released after the paper: 5ZLQ (CZIB, the protein of Fig. 8) and
2HD5 (USP2, a UBP-family protease, the family of Fig. 9), and checks their zinc ligands.

Usage: scan_proteome.py CANDIDATES_DIR HUMAN_PROFILES_NPZ SAMPLE_TSV DOWNLOADS_DIR OUT_DIR
(CANDIDATES_DIR holds candidates.tsv and profiles.npz from run_svm.py prepare; DOWNLOADS_DIR holds
5zlq.cif.gz and 2hd5.cif.gz)
"""
import csv
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import spsvm

MIN_WEIGHT = 0.015
PAPER_CONFIRMED_SHARE = round((3207 - 965) / 3207, 3)
FIG8 = {"protein": "NP_060357.1", "residues": {"Cys31": 33, "Cys34": 36, "Cys65": 67, "Cys68": 70},
        "published": {"Cys31": "0.90", "Cys34": "0.98", "Cys65": "0.67", "Cys68": "0.82"}}
FIG9 = {"protein": "XP_374396.2", "residues": {"Cys140": 372, "Cys143": 375, "Cys187": 419, "Cys190": 422},
        "published": {"Cys140": "0.99", "Cys143": "0.99", "Cys187": "0.99", "Cys190": "0.99"}}
USP_MOTIF = re.compile(r"(?=(C..C.{43,50}C..C))")
ADAMTS_MOTIF = re.compile(r"(?=(H...H.....H))")


DONORS = {"SG", "ND1", "NE2", "OD1", "OD2", "OE1", "OE2"}


def zinc_ligands(path):
    """Side-chain donors within 3 A of each zinc ion: [[(chain, residue number, name), ...], ...]."""
    import gemmi

    m = gemmi.read_structure(str(path))[0]
    sites = []
    for c in m:
        for r in c:
            for z in r:
                if z.element.name == "Zn":
                    sites.append(sorted((c2.name, res.seqid.num, res.name) for c2 in m for res in c2 for a in res
                                        if a.name in DONORS and a.pos.dist(z.pos) <= 3.0))
    return sites


def later_structures(dl):
    cz = zinc_ligands(Path(dl) / "5zlq.cif.gz")
    pos = sorted({n for site in cz for _, n, _ in site})
    czib = {"passed": pos == [33, 36, 67, 70],
            "detail": f"5ZLQ (2018) binds zinc with Cys{', Cys'.join(map(str, pos))} of NP_060357.1, the paper's predicted CX(2)CX(33)C (Cys31, Cys34, Cys68) and its proposed fourth ligand Cys65 (CX2CX30CX2C overall)"}
    us = zinc_ligands(Path(dl) / "2hd5.cif.gz")
    nums = sorted(n for _, n, name in us[0] if name == "CYS") if us else []
    gaps = [b - a - 1 for a, b in zip(nums, nums[1:])]
    usp = {"passed": len(nums) == 4 and gaps[0] == 2 and 43 <= gaps[1] <= 50 and gaps[2] == 2,
           "detail": f"2HD5 (USP2, 2006) binds zinc with Cys{', Cys'.join(map(str, nums))}: a CX{gaps[0] if gaps else '?'}CX{gaps[1] if len(gaps) > 1 else '?'}CX{gaps[2] if len(gaps) > 2 else '?'}C site, as predicted for the UBP family"}
    return {"czib": czib, "usp": usp}


def chde_chain(name, prof):
    """SPCHDE-SVM candidates of a protein: C and H, and D and E with Pr(D) + Pr(E) >= 0.8."""
    de = prof.frequencies[:, 3] + prof.frequencies[:, 6]  # columns A R N D C Q E ...
    cands = {i: None for i, a in enumerate(prof.sequence) if prof.weight[i] >= MIN_WEIGHT
             and (a in "CH" or (a in "DE" and de[i] >= 0.8))}
    return spsvm.chain_from_profile(name, prof, candidates=cands)


def clopper_pearson(k, n):
    """Exact two-sided 95% interval of a binomial share."""
    from scipy.stats import beta

    lo = 0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k))
    return [round(lo, 3), round(hi, 3)]


def estimate(sample, called):
    """Stratified estimate of the number of zinc proteins in the 27,960 of Build 35.1."""
    strata = defaultdict(lambda: {"n": 0, "called": 0, "size": 0})
    for r in sample:
        if r["group"].startswith("sample:"):
            s = strata[r["flags"]]
            s["n"] += 1
            s["called"] += called[r["protein"]]
            s["size"] = int(r["stratum_size"])
    total = var = 0.0
    for s in strata.values():
        p = s["called"] / s["n"]
        total += s["size"] * p
        var += s["size"] ** 2 * p * (1 - p) / s["n"]
    # A stratum where none of the sampled proteins is called has zero binomial variance, which
    # understates the uncertainty: bound its share by the exact (Clopper-Pearson) one-sided 97.5%
    # limit, 1 - 0.025^(1/n), and add that bound to the upper end of the interval.
    zero_bound = sum(s["size"] * (1 - 0.025 ** (1 / s["n"])) for s in strata.values() if s["called"] == 0)
    se = math.sqrt(var)
    est = {"strata": dict(strata), "estimated_zinc_proteins": round(total), "standard_error": round(se),
           "zero_strata_upper_bound": round(zero_bound),
           "interval_95": [round(total - 1.96 * se), round(total + 1.96 * se + zero_bound)],
           # agreement with the published calls (column 3 of Additional file 3) in the sample
           "published_called_share_ours": {k: round(v["called"] / v["n"], 3) for k, v in strata.items()},
           "published_called_share_ours_ci_95": {k: clopper_pearson(v["called"], v["n"]) for k, v in strata.items()}}
    # Previously identified (column 2 = X) proteins not confirmed: X/X called "-" plus X/- called "-".
    prev = [k for k in strata if k.startswith("X/")]
    est["previously_identified_not_confirmed"] = round(sum(strata[k]["size"] * (1 - strata[k]["called"] / strata[k]["n"]) for k in prev))
    size_prev = sum(strata[k]["size"] for k in prev)
    conf = sum(strata[k]["size"] * strata[k]["called"] / strata[k]["n"] for k in prev) / size_prev
    se_conf = math.sqrt(sum(strata[k]["size"] ** 2 * (strata[k]["called"] / strata[k]["n"]) * (1 - strata[k]["called"] / strata[k]["n"]) / strata[k]["n"] for k in prev)) / size_prev
    est["previously_identified_confirmed_share"] = round(conf, 3)
    est["previously_identified_confirmed_share_ci_95"] = [round(conf - 1.96 * se_conf, 3), round(conf + 1.96 * se_conf, 3)]
    est["new_predictions"] = round(sum(strata[k]["size"] * strata[k]["called"] / strata[k]["n"] for k in strata if not k.startswith("X/")))
    new = [strata[k] for k in strata if not k.startswith("X/")]
    se_new = math.sqrt(sum(s["size"] ** 2 * (s["called"] / s["n"]) * (1 - s["called"] / s["n"]) / s["n"] for s in new))
    zb_new = sum(s["size"] * (1 - 0.025 ** (1 / s["n"])) for s in new if s["called"] == 0)
    est["new_predictions_interval_95"] = [max(0, round(est["new_predictions"] - 1.96 * se_new)),
                                          round(est["new_predictions"] + 1.96 * se_new + zb_new)]

    return est


def scan(model, params, human, sample, margins=None):
    """Predict every sampled protein with ``model`` and the Platt constants of ``params``.

    Returns (results, called, probs): the proteome estimate, Figs 8 and 9, the USP and ADAM-TS
    examples. ``margins`` (from an earlier call, results["_margins"]) skips the SVMs.
    """
    margins = margins or {}
    called, probs = {}, {}
    for r in sample:
        n = r["protein"]
        if n not in margins:
            ch = spsvm.chain_from_profile(n, human[n], residues="CH", min_weight=MIN_WEIGHT)
            margins[n] = model.margins(ch)
        loc, sp = margins[n]
        probs[n] = spsvm.gate(loc, sp, params)
        called[n] = spsvm.predict_protein(probs[n], 0.7, 3)
    est = estimate(sample, called)

    def fig(spec):
        pr = probs[spec["protein"]]
        return {k: {"position": p, "ours": round(pr[p - 1]["gated"], 2) if (p - 1) in pr else None,
                    "published": spec["published"][k]} for k, p in spec["residues"].items()}

    # USP family: proteins with a CX2CX(43-50)CX2C motif whose four cysteines are all above 0.7
    # (and, as a sensitivity, at least three of the four: the paper's protein call asks for three).
    usp = [r["protein"] for r in sample if r["group"] == "family:USP" or (r["protein"] == FIG9["protein"])]
    usp_hit, usp_three = [], []
    for n in usp:
        seq = human[n].sequence
        four = three = False
        for m in USP_MOTIF.finditer(seq):
            s = m.start()
            g = m.group(1)
            pos = [s, s + 3, s + len(g) - 4, s + len(g) - 1]
            above = sum(probs[n].get(p, {"gated": 0})["gated"] > 0.7 for p in pos)
            four |= above == 4
            three |= above >= 3
        if four:
            usp_hit.append(n)
        if three:
            usp_three.append(n)
    adam = [r["protein"] for r in sample if r["group"] == "family:ADAMTS"]
    third, first_two, partial = [], 0, 0
    for n in adam:
        seq = human[n].sequence
        for m in ADAMTS_MOTIF.finditer(seq):
            s = m.start()
            pos = [s, s + 4, s + 10]
            if all(p in probs[n] for p in pos):
                v = [probs[n][p]["gated"] for p in pos]
                first_two += v[0] > 0.7 and v[1] > 0.7
                partial += v[0] > 0.7 and v[1] > 0.7 and v[2] <= 0.7  # only a part of the motif predicted
                third.append(v[2])
                break
    res = {"proteome": est, "fig8": fig(FIG8), "fig9": fig(FIG9),
           "usp": {"proteins": len(usp), "with_predicted_cx2cx43_50cx2c": len(usp_hit),
                   "with_three_of_four_above_0.7": len(usp_three), "called": sum(called[n] for n in usp)},
           "adamts": {"proteins": len(adam), "with_motif": len(third), "first_two_h_above_0.7": first_two,
                      "first_two_h_above_threshold_in_all": "yes" if third and first_two == len(third) else "no",
                      "third_h_mean": round(sum(third) / len(third), 2) if third else None,
                      "first_two_above_third_not": partial},
           "fig8_top4": sorted(p + 1 for p in sorted(probs[FIG8["protein"]], key=lambda q: -probs[FIG8["protein"]][q]["gated"])[:4]),
           "fig8_called": called[FIG8["protein"]], "fig9_called": called[FIG9["protein"]],
           "_margins": margins}
    return res, called, probs


def main(cand_dir, human_npz, sample_tsv, dl, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    profiles = spsvm.read_profiles(Path(cand_dir) / "profiles.npz")
    cands = defaultdict(dict)
    folds = {}
    for r in csv.DictReader(open(Path(cand_dir) / "candidates.tsv"), delimiter="\t"):
        if r["variant"] == "CH" and r["set"] == "cv":
            cands[r["chain"]][int(r["pos"])] = int(r["label"])
            folds[r["chain"]] = r["fold"]
    train = [spsvm.Chain(c, profiles[c].sequence, spsvm.descriptors(profiles[c]), cands[c]) for c in sorted(cands)]
    model = spsvm.SPSVM("CH").fit(train)

    # Sensitivity (a hypothesis test, not agreement): Platt constants refitted to the held-out
    # margins of our profiles over the paper's five CV folds, in place of those of Additional file 1.
    lm, ly, sm, sy = [], [], [], []
    for k in "01234":
        m = spsvm.SPSVM("CH").fit([c for c in train if folds[c.name] != k])
        for c in train:
            if folds[c.name] != k:
                continue
            loc, sp = m.margins(c)
            for p, f in loc.items():
                lm.append(f)
                ly.append(c.candidates[p])
            for (i, j), f in sp.items():
                sm.append(f)
                sy.append(1 if (c.candidates[i] and c.candidates[j]) else 0)
    la, lb = spsvm.fit_platt(lm, ly)
    sa, sb = spsvm.fit_platt(sm, sy)
    refit = {"local": dict(model.params["local"], A=la, B=lb), "semipattern": dict(model.params["semipattern"], A=sa, B=sb)}

    human = spsvm.read_profiles(human_npz)
    sample = list(csv.DictReader(open(sample_tsv), delimiter="\t"))
    res, called, probs = scan(model, model.params, human, sample)
    _, _, probs_refit = scan(model, refit, human, sample, margins=res.pop("_margins"))
    called_refit = {n: spsvm.predict_protein(probs_refit[n], 0.7, 3) for n in probs_refit}
    with open(out / "human_predictions.tsv", "w") as f:
        f.write("protein\tgroup\tflags\tcalled\tresidues_above_0.7\n")
        for r in sample:
            n = r["protein"]
            f.write(f"{n}\t{r['group']}\t{r['flags']}\t{int(called[n])}\t{sum(v['gated'] > 0.7 for v in probs[n].values())}\n")
    sens = {"platt": {"local": [round(la, 4), round(lb, 4)], "semipattern": [round(sa, 4), round(sb, 4)],
                      "paper_local": [model.params["local"]["A"], model.params["local"]["B"]],
                      "paper_semipattern": [model.params["semipattern"]["A"], model.params["semipattern"]["B"]]},
            "proteome": estimate(sample, called_refit),
            "fig8": {k: round(probs_refit[FIG8["protein"]][p - 1]["gated"], 2) for k, p in FIG8["residues"].items()},
            "fig9": {k: round(probs_refit[FIG9["protein"]][p - 1]["gated"], 2) for k, p in FIG9["residues"].items()}}
    # The SPCHDE-SVM on the same sample: candidates C and H, and D and E whose profile gives
    # Pr(D) + Pr(E) >= 0.8 (the paper's filter), all with relative weight >= 0.015.
    chde_c = defaultdict(dict)
    for r in csv.DictReader(open(Path(cand_dir) / "candidates.tsv"), delimiter="\t"):
        if r["variant"] == "CHDE" and r["set"] == "cv":
            chde_c[r["chain"]][int(r["pos"])] = int(r["label"])
    chde = spsvm.SPSVM("CHDE").fit([spsvm.Chain(c, profiles[c].sequence, spsvm.descriptors(profiles[c]), chde_c[c]) for c in sorted(chde_c)])
    called_chde = {}
    for r in sample:
        n = r["protein"]
        called_chde[n] = spsvm.predict_protein(chde.predict_chain(chde_chain(n, human[n])), 0.7, 3)
    e_chde = estimate(sample, called_chde)
    e_ch = res["proteome"]
    res["spchde"] = {"estimated_zinc_proteins": e_chde["estimated_zinc_proteins"], "standard_error": e_chde["standard_error"],
                     "interval_95": e_chde["interval_95"],
                     "relative_difference_to_spch": round(abs(e_chde["estimated_zinc_proteins"] - e_ch["estimated_zinc_proteins"]) / e_ch["estimated_zinc_proteins"], 3),
                     "calls_differ_in_sample": sum(called_chde[n] != called[n] for n in called)}
    res["spchde"]["very_similar_to_spch"] = "yes" if res["spchde"]["relative_difference_to_spch"] <= 0.10 else "no"
    res["later"] = later_structures(dl)
    # The abstract's conclusions, answered on our run ("yes"/"no"; results_notes.json claims).
    conf_hi = res["proteome"]["previously_identified_confirmed_share_ci_95"][1]
    res["claims"] = {
        # "in good agreement with ... previous, highly manually curated, efforts": the paper confirms
        # 3,207 - 965 = 2,242 of the 3,207 previously identified proteins (69.9%); ours not below it.
        "confirmed_share_not_below_paper": "yes" if conf_hi >= PAPER_CONFIRMED_SHARE else "no",
        # "Some unprecedented zinc-binding sites could be identified": the two examples called.
        "fig8_protein_called": "yes" if res["fig8_called"] else "no",
        "fig9_protein_called": "yes" if res["fig9_called"] else "no",
        "spchde_very_similar_to_spch": res["spchde"]["very_similar_to_spch"],
        # "About 50 human chains annotated as ubiquitin-specific protease and predicted to bind zinc with a
        # CX(2)CX(43-50)CX(2)C pattern": ours within 10% of 50 (45 to 55), as c7's 'very similar'.
        "usp_about_50_with_predicted_motif": "yes" if 45 <= res["usp"]["with_predicted_cx2cx43_50cx2c"] <= 55 else "no",
        # "... confirm their potential capability of binding zinc": the homology models are not rebuilt; the
        # later structure of a UBP-family protease (2HD5) binds zinc at a CX2CX43CX2C.
        "usp_family_site_in_later_structure": "yes" if res["later"]["usp"]["passed"] else "no",
        # "In some cases the SVMs ... can predict only a part of the pattern" (ADAM-TS): more than half of
        # the ADAM-TS chains with the motif get the first two histidines above 0.7 and the third not, and the
        # third histidine's mean is below 0.5 ('often predicted with very low values').
        "adamts_only_part_of_motif_in_most": "yes" if res["adamts"]["with_motif"] and res["adamts"]["first_two_above_third_not"] > res["adamts"]["with_motif"] / 2 else "no",
        "adamts_third_h_low": "yes" if res["adamts"]["third_h_mean"] is not None and res["adamts"]["third_h_mean"] < 0.5 else "no"}
    res["sensitivity_platt_refit"] = sens
    json.dump(res, open(out / "proteome.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:6])
