"""Merge the pipeline's numbers with the hand-written notes into results.json.

usage: build_results.py OUTPUT_DIR NOTES.json RESULTS.json [--environment ENV.json]

OUTPUT_DIR holds crossval.json, nonredundant.json, predict.json, variants.json, alignment.json, supplement.json,
figures.json and package.json. NOTES.json (results_notes.json) holds what a person writes: labels, sources, assumptions,
causes and the paper's claims; its {placeholders} are filled from the numbers. The paper's printed values are
typed here once, as strings, next to the code that computes ours. Verdicts are not written here:
check_results.py --write computes them.
"""
import argparse
import json
import math
import os

ap = argparse.ArgumentParser()
ap.add_argument("output")
ap.add_argument("notes")
ap.add_argument("results")
ap.add_argument("--environment")
args = ap.parse_args()


def load(name):
    with open(os.path.join(args.output, name)) as f:
        return json.load(f)


cv, nr, pred, var, sup, figs, pkg, al = (load(n + ".json") for n in
                                         ("crossval", "nonredundant", "predict", "variants", "supplement", "figures", "package", "alignment"))
notes = json.load(open(args.notes))
RUNS = cv["runs"]
TYPES = {"CRD": "crd", "NCRD": "ncrd"}


def mean_field(name, expected, st):
    """A mean over our runs against a printed mean: the band is two standard errors of our mean."""
    return {"name": name, "expected": expected, "observed": st["mean"], "noise": {"mc_se": round(st["sd"] / math.sqrt(len(st["runs"])), 6)}}


def sd_field(name, expected, st):
    """The standard deviation over our runs against a printed one: an SD of n runs has a standard error of
    about SD / sqrt(2 (n - 1))."""
    return {"name": name, "expected": expected, "observed": st["sd"],
            "noise": {"mc_se": round(st["sd"] / math.sqrt(2 * (len(st["runs"]) - 1)), 6)}}


def exact(name, expected, observed):
    return {"name": name, "expected": expected, "observed": observed}


def yes(flag):
    return "yes" if flag else "no"


# The paper's printed values (Tables 1, S1 and S4, the text of Results and the supplement).
PAPER = {
    "CRD": {"drugs": "352", "auc": ("0.93", "0.003"), "recall": ("0.89", "0.01"), "precision": ("0.84", "0.01"),
            "dissimilar": {"drugs": ("186", "2"), "auc": ("0.9", "0.005")},
            "single": {"chemical": ("0.86", "0.002"), "ligand": ("0.86", "0.003"), "side_effect": ("0.53", "0.004"),
                       "atc": ("0.8", "0.003"), "go": ("0.79", "0.003"), "ppi": ("0.81", "0.002"), "sequence": ("0.8", "0.004")},
            "without_atc": ("0.92", "0.002"), "predicted": "14698", "cutoff": "0.426", "novel_drugs": "1781",
            "spearman": "0.77", "pearson": "0.79", "other_share": "8", "other_call": "not significant"},
    "NCRD": {"drugs": "671", "auc": ("0.96", "6e-4"), "recall": ("0.93", "0.004"), "precision": ("0.88", "0.004"),
             "dissimilar": {"drugs": ("301", "3"), "auc": ("0.95", "0.004")},
             "single": {"chemical": ("0.87", "0.001"), "ligand": ("0.88", "0.001"), "side_effect": ("0.57", "0.002"),
                        "atc": ("0.83", "0.002"), "go": ("0.86", "0.002"), "ppi": ("0.86", "0.002"), "sequence": ("0.86", "0.001")},
             "without_atc": ("0.94", "7e-4"), "without_targets": ("0.95", "0.005"), "predicted": "28108", "cutoff": "0.477",
             "novel_drugs": "3208", "spearman": "0.59", "pearson": "0.48", "other_share": "5", "other_call": "significant"},
}
MEASURE_LABEL = {"chemical": "Chemical", "ligand": "Ligand chemical similarity", "side_effect": "Side effects", "atc": "ATC",
                 "go": "Drug targets GO semantic similarity", "ppi": "Drug targets PPI distance",
                 "sequence": "Drug targets sequence alignment"}
fields, facts = {}, {"runs": RUNS}

for kind, t in TYPES.items():
    p, k = PAPER[kind], cv["kinds"][kind]
    u = k["universes"]["own_type"]
    sub = k["subsets"]
    e5 = nr["kinds"][kind]["0.5"]
    fields[f"table1.all.{t}"] = [exact("# Drugs", p["drugs"], k["drugs"]), mean_field("AUC", p["auc"][0], u["auc"]),
                                 sd_field("AUC, standard deviation", p["auc"][1], u["auc"])]
    fields[f"text.best_f1.{t}"] = [mean_field("Recall at the best F1", p["recall"][0], u["recall"]),
                                   sd_field("Recall, standard deviation", p["recall"][1], u["recall"]),
                                   mean_field("Precision at the best F1", p["precision"][0], u["precision"]),
                                   sd_field("Precision, standard deviation", p["precision"][1], u["precision"])]
    fields[f"table1.dissimilar.{t}"] = [mean_field("# Drugs", p["dissimilar"]["drugs"][0], e5["drugs_kept"]),
                                        sd_field("# Drugs, standard deviation", p["dissimilar"]["drugs"][1], e5["drugs_kept"]),
                                        mean_field("AUC", p["dissimilar"]["auc"][0], e5["auc"]),
                                        sd_field("AUC, standard deviation", p["dissimilar"]["auc"][1], e5["auc"])]
    rows = [mean_field("All", p["auc"][0], u["auc"]), sd_field("All, standard deviation", p["auc"][1], u["auc"])]
    for key, (m, s) in p["single"].items():
        rows += [mean_field(MEASURE_LABEL[key], m, sub[f"only_{key}"]), sd_field(f"{MEASURE_LABEL[key]}, standard deviation", s, sub[f"only_{key}"])]
    fields[f"tableS1.{t}"] = rows
    rows = [exact("ATC similarity excluded, # drugs", p["drugs"], k["drugs"]),
            mean_field("ATC similarity excluded, AUC", p["without_atc"][0], sub["without_atc"]),
            sd_field("ATC similarity excluded, standard deviation", p["without_atc"][1], sub["without_atc"])]
    if "without_targets" in p:
        rows += [exact("Drug targets similarities excluded, # drugs", p["drugs"], k["drugs"]),
                 mean_field("Drug targets similarities excluded, AUC", p["without_targets"][0], sub["without_targets"]),
                 sd_field("Drug targets similarities excluded, standard deviation", p["without_targets"][1], sub["without_targets"])]
    fields[f"tableS4.{t}"] = rows
    q = pred["kinds"][kind]
    fields[f"text.predictions.{t}"] = [
        {"name": "Predicted interactions", "expected": p["predicted"], "observed": q["predicted"]["mean"], "noise": {"runs": q["predicted"]["runs"]}},
        {"name": "Score cutoff (lowest score in Table S2)", "expected": p["cutoff"], "observed": round(q["cutoff"], 4),
         "noise": {"runs": u["cutoff"]["runs"]}},
        {"name": "Predictions involving drugs with no known interaction", "expected": p["novel_drugs"],
         "observed": q["involving_novel_drugs"]["mean"], "noise": {"runs": q["involving_novel_drugs"]["runs"]}},
    ]
    logp = q["log10_p_other_type"]["mean"]
    other = "NCRDs" if kind == "CRD" else "CRDs"
    fields[f"text.cross_type.{t}"] = [
        {"name": f"Known {other} among the predicted {kind}s (%)", "expected": p["other_share"],
         "observed": round(q["share_other_type"]["mean"], 2), "noise": {"runs": q["share_other_type"]["runs"]}},
        exact("Enrichment at P < 0.05 (hypergeometric)", p["other_call"], "significant" if logp < math.log10(0.05) else "not significant"),
    ]
    fields[f"text.correlation.{t}"] = [
        {"name": "Spearman correlation, known against predicted interactors per drug", "expected": p["spearman"],
         "observed": q["spearman_known_predicted"]["mean"], "noise": {"runs": q["spearman_known_predicted"]["runs"]}},
        {"name": "Pearson correlation", "expected": p["pearson"], "observed": q["pearson_known_predicted"]["mean"],
         "noise": {"runs": q["pearson_known_predicted"]["runs"]}},
    ]
    best_single = max(p["single"], key=lambda key: sub[f"only_{key}"]["mean"])
    drop = max(u["auc"]["mean"] - sub[f"without_{key}"]["mean"] for key in p["single"])
    naive_best = max(k["naive"], key=lambda key: k["naive"][key]["mean"])
    naive_max = k["naive"][naive_best]["mean"]
    dn = k["double_negatives"]
    dn_change = abs(dn["mean"] - u["auc"]["mean"])
    dn_se = math.sqrt(dn["sd"] ** 2 / RUNS + u["auc"]["sd"] ** 2 / RUNS)
    lig = abs(e5["auc"]["mean"] - e5["auc_without_ligand"]["mean"])
    v = var["kinds"][kind]
    facts.update({
        f"{t}_auc": f"{u['auc']['mean']:.4f}", f"{t}_auc_sd": f"{u['auc']['sd']:.4f}", f"{t}_auc2": f"{u['auc']['mean']:.2f}",
        f"{t}_recall": f"{u['recall']['mean']:.3f}", f"{t}_precision": f"{u['precision']['mean']:.3f}",
        f"{t}_auc_known_ddi": f"{k['universes']['known_ddi']['auc']['mean']:.4f}", f"{t}_auc_all": f"{k['universes']['all']['auc']['mean']:.4f}",
        f"{t}_fold_mean": f"{u['auc_fold_mean']['mean']:.4f}",
        f"{t}_best_single": MEASURE_LABEL[best_single], f"{t}_best_single_auc": f"{sub[f'only_{best_single}']['mean']:.4f}",
        f"{t}_max_drop": f"{drop:.4f}", f"{t}_naive_best": MEASURE_LABEL[naive_best], f"{t}_naive_max": f"{naive_max:.4f}",
        f"{t}_dn_change": f"{dn_change:.4f}", f"{t}_dn_se": f"{dn_se:.5f}",
        f"{t}_nr_drugs": f"{e5['drugs_kept']['mean']:.1f}", f"{t}_nr_drugs_sd": f"{e5['drugs_kept']['sd']:.1f}",
        f"{t}_nr_drugs_inter": f"{e5['drugs_with_interactions']['mean']:.1f}",
        f"{t}_nr_auc": f"{e5['auc']['mean']:.4f}", f"{t}_nr_auc_nolig": f"{e5['auc_without_ligand']['mean']:.4f}", f"{t}_nr_lig_diff": f"{lig:.4f}",
        f"{t}_predicted": f"{q['predicted']['mean']:,.0f}", f"{t}_cutoff": f"{q['cutoff']:.3f}",
        f"{t}_other_share": f"{q['share_other_type']['mean']:.1f}", f"{t}_other_log10p": f"{logp:.1f}",
        f"{t}_novel": f"{q['involving_novel_drugs']['mean']:,.0f}",
        f"{t}_spearman": f"{q['spearman_known_predicted']['mean']:.2f}", f"{t}_pearson": f"{q['pearson_known_predicted']['mean']:.2f}",
        f"{t}_spearman_all": f"{q['spearman_all_drugs']['mean']:.2f}",
        f"{t}_v_exclude": f"{v['exclude_other_type']['mean']:.4f}", f"{t}_v_symmetric": f"{v['symmetric_features']['mean']:.4f}",
        f"{t}_v_long": f"{v['long_fit']['mean']:.4f}", f"{t}_v_long_change": f"{max(v['long_fit_max_score_change']['runs']):.1e}",
        f"{t}_v_hide": f"{v['hide_test_fold']['mean']:.4f}", f"{t}_v_shown": f"{v['hide_test_fold_same_draws_not_hidden']['mean']:.4f}",
        f"{t}_other_among_own": f"{v['known_other_type_among_own_drugs']:,}", f"{t}_pairs_own": f"{v['pairs_among_own_drugs']:,}",
        f"{t}_pred_paper_cutoff": f"{q['predicted_at_paper_cutoff']['mean']:,.0f}",
        f"{t}_other_share_paper_cutoff": f"{q['share_other_type_at_paper_cutoff']['mean']:.1f}",
        f"{t}_novel_paper_cutoff": f"{q['involving_novel_drugs_at_paper_cutoff']['mean']:,.0f}",
        f"{t}_pred_all": f"{q['other_universes']['all']['predicted']['mean']:,.0f}",
        f"{t}_pred_known_ddi": f"{q['other_universes']['known_ddi']['predicted']['mean']:,.0f}",
        f"{t}_other_share_all": f"{q['other_universes']['all']['share_other_type']['mean']:.1f}",
        f"{t}_pearson_all": f"{q['other_universes']['all']['pearson_known_predicted']['mean']:.2f}",
        f"{t}_pearson_known_ddi": f"{q['other_universes']['known_ddi']['pearson_known_predicted']['mean']:.2f}",
        f"{t}_novel_all": f"{q['other_universes']['all']['involving_novel_drugs']['mean']:,.0f}",
        f"{t}_chem_known_ddi": f"{k['universes']['known_ddi']['subsets']['only_chemical']['mean']:.4f}",
        f"{t}_chem_all": f"{k['universes']['all']['subsets']['only_chemical']['mean']:.4f}",
        f"{t}_noatc_known_ddi": f"{k['universes']['known_ddi']['subsets']['without_atc']['mean']:.4f}",
        f"{t}_noatc_all": f"{k['universes']['all']['subsets']['without_atc']['mean']:.4f}",
        f"{t}_notargets_known_ddi": f"{k['universes']['known_ddi']['subsets']['without_targets']['mean']:.4f}",
        f"{t}_notargets_all": f"{k['universes']['all']['subsets']['without_targets']['mean']:.4f}",
        f"{t}_naive_list_known_ddi": ", ".join(f"{k['universes']['known_ddi']['naive'][key]['mean']:.3f}" for key in ("chemical", "ligand", "side_effect", "atc", "sequence", "ppi", "go")),
        f"{t}_naive_list_all": ", ".join(f"{k['universes']['all']['naive'][key]['mean']:.3f}" for key in ("chemical", "ligand", "side_effect", "atc", "sequence", "ppi", "go")),
        f"{t}_single_chem": f"{sub['only_chemical']['mean']:.4f}", f"{t}_without_atc": f"{sub['without_atc']['mean']:.4f}",
        f"{t}_without_targets": f"{sub['without_targets']['mean']:.4f}",
    })
    facts[f"{t}_naive_list"] = ", ".join(f"{k['naive'][key]['mean']:.3f}" for key in ("chemical", "ligand", "side_effect", "atc", "sequence", "ppi", "go"))
    fields.setdefault("text.single_measure", []).extend([
        exact(f"{kind}s: the single measure with the highest AUC", "Ligand chemical similarity", MEASURE_LABEL[best_single]),
        mean_field(f"{kind}s: its AUC", p["single"]["ligand"][0], sub["only_ligand"]),
        exact(f"{kind}s: removing any one measure lowers the AUC by less than 0.02", "yes", yes(drop < 0.02)),
    ])
    fields.setdefault("text.nonredundant", []).append(
        exact(f"{kind}s: AUC difference without the ligand measure below 0.01 (Tc 0.5)", "yes", yes(lig < 0.01)))
    fields.setdefault("text.naive", []).extend([
        exact(f"{kind}s: every naive AUC below 0.6", "yes", yes(naive_max < 0.6)),
        exact(f"{kind}s: the naive measure with the highest AUC", "Chemical" if kind == "CRD" else "Drug targets GO semantic similarity",
              MEASURE_LABEL[naive_best]),
    ])
    fields.setdefault("text.double_negatives", []).append(
        exact(f"{kind}s: AUC changes by less than 1e-4 with twice as many negatives", "yes", yes(dn_change < 1e-4)))

# Figures: the values read off the published pictures against ours.
for fig in ("figS1", "figS6", "figS7"):
    for kind, t in TYPES.items():
        fields[f"{fig}.{t}"] = [f for f in figs["figures"][fig]["fields"] if f["name"].startswith(kind + "s") or f"({kind}s)" in f["name"]]
ORDER = ("chemical", "ligand", "side_effect", "atc", "sequence", "ppi", "go")
for kind, t in TYPES.items():
    pubv = [figs["figures"]["figS6"]["published"][kind][b] for b in "ABCDEFG"]
    k = cv["kinds"][kind]
    ours = [k["naive"][key]["mean"] for key in ORDER]
    wide = [k["universes"]["all"]["naive"][key]["mean"] for key in ORDER]
    facts[f"{t}_naive_max_gap"] = f"{max(abs(o - q) for o, q in zip(ours, pubv)):.3f}"
    facts[f"{t}_naive_away_all"] = sum(abs(w - q) > abs(o - q) for w, o, q in zip(wide, ours, pubv))
facts["ncrd_pred_excess"] = f"{100 * (pred['kinds']['NCRD']['predicted']['mean'] / 28108 - 1):.0f}"
facts["figS1_green_rest"] = ", ".join(f"{v:.3f}" for v in figs["figures"]["figS1"]["published"]["NCRDs"][1:])
facts["figS1_ours_rest"] = ", ".join(f"{nr['kinds']['NCRD'][c]['auc']['mean']:.3f}" for c in ("0.6", "0.7", "0.8"))
facts["figS1_magenta_gap"] = f"{max(abs(nr['kinds']['NCRD'][c]['auc']['mean'] - v) for c, v in zip(('0.5', '0.6', '0.7', '0.8'), figs['figures']['figS1']['published']['NCRDs w/o ligand'])):.3f}"
facts["figS1_green_05"] = f"{figs['figures']['figS1']['published']['NCRDs'][0]:.3f}"
facts["figS1_magenta_05"] = f"{figs['figures']['figS1']['published']['NCRDs w/o ligand'][0]:.3f}"
facts["figS6_ncrd_go"] = f"{figs['figures']['figS6']['published']['NCRD']['G']:.3f}"
facts["figS6_crd_list"] = ", ".join(f"{figs['figures']['figS6']['published']['CRD'][b]:.3f}" for b in "ABCDEFG")
facts["figS6_ncrd_list"] = ", ".join(f"{figs['figures']['figS6']['published']['NCRD'][b]:.3f}" for b in "ABCDEFG")
facts["figS1_outside"] = figs["figures"]["figS1"]["points_outside_axis"]
facts["figS6_outside"] = figs["figures"]["figS6"]["points_outside_axis"]

# The paper's own tables, recounted.
g, s2, s3 = sup["gold"], sup["tableS2"], sup["tableS3"]
fields["text.gold"] = [exact("CRDs", "5039", g["CRD"]["interactions"]), exact("Drugs with a CRD", "352", g["CRD"]["drugs"]),
                       exact("NCRDs", "20452", g["NCRD"]["interactions"]), exact("Drugs with an NCRD", "671", g["NCRD"]["drugs"]),
                       exact("Drugs", "807", g["CRD"]["matrix_drugs"]), exact("Pairs scored, CRDs", "320182", g["CRD"]["pairs_not_known"]),
                       exact("Pairs scored, NCRDs", "304769", g["NCRD"]["pairs_not_known"])]
fields["tableS2"] = [exact("Novel predicted CRDs (rows)", "11445", s2["CRD"]["rows"]), exact("Novel predicted NCRDs (rows)", "18601", s2["NCRD"]["rows"])]
fields["tableS3"] = [exact("Novel predicted CRDs in drug combinations", "3", s3["CRD"]), exact("Novel predicted NCRDs in drug combinations", "12", s3["NCRD"]),
                     exact("Of these NCRDs, predicted 'generally avoid'", "2", len(s3["NCRD_generally_avoid"]))]
T2 = {"CRD": {"Contraindicate": "1", "Generally avoid": "5", "Adjust dosage": "2", "Monitor": "89",
              "sub": {"Decrease Dosage": "27", "Increase Dosage": "24", "Limit Dosage": "49"}},
      "NCRD": {"Contraindicate": "1", "Generally avoid": "7", "Adjust dosage": "1", "Monitor": "88",
               "sub": {"Decrease Dosage": "43", "Increase Dosage": "2", "Increase Dosage Interval": "51"}}}
rows = []
for kind, spec in T2.items():
    for name in ("Contraindicate", "Generally avoid", "Adjust dosage", "Monitor"):
        rows.append(exact(f"{kind}s, {name} (% of predictions)", spec[name], round(s2[kind]["percent"][name], 2)))
    for name, v in spec["sub"].items():
        label = "Adjust dosage interval" if name == "Increase Dosage Interval" else name.capitalize()
        rows.append(exact(f"{kind}s, {label} (% of adjust dosage)", v, round(s2[kind]["percent_of_adjust"][name], 2)))
fields["table2.percent"] = rows
S6 = {"CYP3A4": "61", "CYP2D6": "26", "CYP2C9": "12", "CYP1A2": "9", "CYP2C8": "5", "CYP2C1": "3", "CYP2B6": "1"}
fields["tableS6.percent"] = [exact(f"{c[3:]} (% of predictions)", v, round(s2["CRD"]["cyp"]["percent_by_cyp"][c], 2)) for c, v in S6.items()]
facts.update({"s2_crd_rows": f"{s2['CRD']['rows']:,}", "s2_ncrd_rows": f"{s2['NCRD']['rows']:,}",
              "s2_crd_with_rec": f"{s2['CRD']['percent']['with a recommendation']:.1f}", "s2_ncrd_with_rec": f"{s2['NCRD']['percent']['with a recommendation']:.1f}",
              "s2_ncrd_monitor": f"{s2['NCRD']['percent']['Monitor']:.1f}",
              "s2_ncrd_monitor_of_rec": f"{100 * s2['NCRD']['recommendations']['Monitor'] / (s2['NCRD']['rows'] - s2['NCRD']['recommendations']['-']):.1f}",
              "s2_crd_3a4": f"{s2['CRD']['cyp']['percent_by_cyp']['CYP3A4']:.1f}",
              "s2_crd_3a4_rows": f"{round(s2['CRD']['cyp']['percent_by_cyp']['CYP3A4'] * s2['CRD']['rows'] / 100):,}",
              "s2_crd_3a4_of_cyp": f"{100 * s2['CRD']['cyp']['percent_by_cyp']['CYP3A4'] / s2['CRD']['cyp']['percent_with_cyp']:.1f}",
              "s2_crd_3a4_floor": f"{s2['CRD']['cyp']['percent_by_cyp']['CYP3A4'] * s2['CRD']['rows'] / 14698:.1f}",
              "s6_match": " and ".join("CYP" + f["name"].split(" ")[0] for f in fields["tableS6.percent"] if str(round(f["observed"])) == f["expected"]),
              "arith_ok": sup["arithmetic"]["came_back"], "arith_n": sup["arithmetic"]["of"],
              "t2_match": sum(str(round(f["observed"])) == f["expected"] for f in fields["table2.percent"]), "t2_n": len(fields["table2.percent"]),
              "pairs_in_both": g["pairs_in_both"]})
# The test of the supplement's matrices (alignment.py).
for kind, t in TYPES.items():
    e = al["kinds"][kind]
    x = e["cross_validation"]
    facts.update({f"al_{t}_auc": f"{x['as_given']:.4f}", f"al_{t}_null": f"{x['relabelled']['mean']:.4f}",
                  f"al_{t}_null_sd": f"{x['relabelled']['sd']:.4f}", f"al_{t}_z": f"{x['z']:.1f}",
                  f"al_{t}_profile_sig": sum(abs(m["z"]) > 3 for m in e["profile"].values()),
                  f"al_{t}_profile_max_z": f"{max(abs(m['z']) for m in e['profile'].values()):.1f}",
                  f"al_{t}_profile_max_name": MEASURE_LABEL[max(e["profile"], key=lambda key: abs(e["profile"][key]["z"]))].lower(),
                  f"al_{t}_degree": f"{e['degree_score']:.4f}",
                  f"al_{t}_all": f"{e['all_drugs']['as_given']:.4f}", f"al_{t}_all_null": f"{e['all_drugs']['relabelled']['mean']:.4f}",
                  f"al_{t}_all_null_sd": f"{e['all_drugs']['relabelled']['sd']:.4f}"})
facts.update({"al_n": al["relabellings"], "al_both": f"{al['overlap']['as_given']:.0f}", "al_both_null": f"{al['overlap']['relabelled']['mean']:.0f}",
              "al_both_null_sd": f"{al['overlap']['relabelled']['sd']:.0f}", "al_deg": f"{al['degree']['as_given']:.2f}",
              "al_deg_null_sd": f"{al['degree']['relabelled']['sd']:.2f}", "al_drugs_both": f"{al['drugs_in_both']['as_given']:.0f}",
              "al_drugs_both_null": f"{al['drugs_in_both']['relabelled']['mean']:.0f}", "al_drugs_both_null_sd": f"{al['drugs_in_both']['relabelled']['sd']:.0f}",
              "al_shift_orders": f"{al['shifts']['orders_tried']:,}", "al_shift_fewest": al["shifts"]["fewest"]["pairs_in_both"]})
checks = {
    "data.crd_matrix": {"passed": al["overlap"]["as_given"] == 0,
                        "detail": f"{facts['al_both']} pairs are in both the CRD and the NCRD matrix (0 if both are in one drug order; "
                                  f"{facts['al_both_null']}\u00b1{facts['al_both_null_sd']} with the CRD drugs relabelled at random). Cross-validation AUC as given "
                                  f"and relabelled: CRDs {facts['al_crd_auc']} and {facts['al_crd_null']}, NCRDs {facts['al_ncrd_auc']} and {facts['al_ncrd_null']}"},
    "text.arithmetic": {"passed": sup["arithmetic"]["came_back"] == sup["arithmetic"]["of"],
                        "detail": f"{sup['arithmetic']['came_back']} of {sup['arithmetic']['of']} statements recomputed from the paper's own numbers and "
                                  "supplement came back (output/supplement.json lists each)"},
    "package": {"passed": bool(pkg.get("passed")), "detail": pkg.get("detail", "")},
}


class Keep(dict):
    def __missing__(self, key):
        raise KeyError(f"results_notes.json uses {{{key}}}, which build_results.py does not compute")


def fill(obj):
    if isinstance(obj, str):
        return obj.format_map(Keep(facts)) if "{" in obj else obj
    if isinstance(obj, list):
        return [fill(o) for o in obj]
    if isinstance(obj, dict):
        return {k: fill(v) for k, v in obj.items()}
    return obj


# Claims: each test is computed here, on our run.
c = {t: cv["kinds"][kind] for kind, t in TYPES.items()}


def auc2(t):
    return round(c[t]["universes"]["own_type"]["auc"]["mean"] + 1e-12, 2)


def single_ok(t):
    sub, a = c[t]["subsets"], c[t]["universes"]["own_type"]["auc"]["mean"]
    keys = PAPER["CRD"]["single"]
    return max(sub[f"only_{k}"]["mean"] for k in keys) < a and max(a - sub[f"without_{k}"]["mean"] for k in keys) < 0.02


def drop_ok(kind, t, allowed):
    return auc2(t) - round(nr["kinds"][kind]["0.5"]["auc"]["mean"] + 1e-12, 2) <= allowed + 1e-9


def naive_ok(t):
    best = max(v["mean"] for v in c[t]["naive"].values())
    return best < 0.65 and c[t]["universes"]["own_type"]["auc"]["mean"] - best > 0.2


claim_results = {
    "c1": "holds" if auc2("ncrd") == 0.96 else "fails",
    "c2": "holds" if auc2("crd") >= 0.93 else "fails",
    "c3": "holds" if single_ok("crd") and single_ok("ncrd") else ("partly" if single_ok("crd") or single_ok("ncrd") else "fails"),
    "c4": "holds" if drop_ok("CRD", "crd", 0.03) and drop_ok("NCRD", "ncrd", 0.01) else
          ("partly" if drop_ok("CRD", "crd", 0.03) or drop_ok("NCRD", "ncrd", 0.01) else "fails"),
    "c5": "holds" if naive_ok("crd") and naive_ok("ncrd") else ("partly" if naive_ok("crd") or naive_ok("ncrd") else "fails"),
}

causes = notes.get("causes", {})
assumption_sets = notes.get("assumption_sets", {})
items = []
for it in notes["items"]:
    it = dict(it)
    iid = it["id"]
    if it.get("method") == "values":
        v = {"fields": fields[iid], "tolerance": {"printed": True}}
        if it.get("exceptions"):
            v["exceptions"] = fill(it.pop("exceptions"))
        it["values"] = v
    elif it.get("method") == "check":
        it["check"] = checks[iid]
    if "cause_from" in it:
        cause = dict(causes[it.pop("cause_from")])
        if "summary" in it and it.get("method") == "none":
            cause["summary"] = it.pop("summary")
        if "checklist_from" in cause:
            cause["checklist"] = notes["checklists"][cause.pop("checklist_from")]
        it["cause"] = fill(cause)
    if "assumptions_from" in it:
        it["assumptions"] = fill([a for name in it.pop("assumptions_from") for a in assumption_sets[name]])
    if it.get("kind") == "figure" and it.get("outputs"):
        it["layout"] = figs["figures"][iid.split(".")[0]]["layout"]
    items.append(fill(it))
ids = {it["id"] for it in items}
missing = set(fields) - ids
if missing:
    raise SystemExit(f"fields computed for items that results_notes.json does not list: {sorted(missing)}")

claims = []
for cl in notes["claims"]:
    cl = fill(dict(cl))
    cl["result"] = claim_results[cl["id"]]
    claims.append(cl)

run = dict(notes["run"])
if args.environment:
    run["environment"] = json.load(open(args.environment))
result = {"schema": "paper2repro/results/v1", "paper": notes["paper"], "run": run, "session": notes["session"], "skill": notes["skill"],
          "items": items, "claims": claims}
# The numbers behind every compared field, for the repository's results check (make_results_check.py).
with open(os.path.join(args.output, "values.json"), "w") as f:
    json.dump({"items": {it["id"]: it["values"]["fields"] for it in items if it.get("method") == "values"},
               "claims": {cl["id"]: cl["result"] for cl in claims}}, f, indent=1)
    f.write("\n")
with open(args.results, "w") as f:
    json.dump(result, f, indent=1, ensure_ascii=False)
    f.write("\n")
