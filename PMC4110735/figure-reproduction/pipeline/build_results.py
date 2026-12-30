"""Merge results_notes.json (labels, sources, assumptions, causes: written by hand) with the numbers of a
run into results.json; check_results.py then computes every verdict and the summary.

Usage: build_results.py RUN_DIR NOTES.json PAPER_VALUES.json OUT.json [--inputs INPUTS.json]
RUN_DIR holds the pipeline's outputs: dream.json, datasets.json, fig4.json, fig5.json, profiles.json,
enrich.json, claims.json, table3.json, normalisation.json, port_check.json, package.json and figures/.

Numbers in the hand-written prose are not typed: a note may hold {{name}}, which is replaced by the run's
number of that name (facts(), below); an unknown name stops the build. The page's prose, filled the same
way, is written to RUN_DIR/page.json for build_page.py and readme_results.py. The paper's claims
(notes "claims") get their result here, from the items' numbers, by the rule written beside each.
"""
import copy, datetime, json, math, os, platform, re, sys

M = ["gecon", "aracne", "clr", "mrnet"]
NAMES = {"gecon": "GeCON", "aracne": "ARACNE", "clr": "CLR", "mrnet": "MRNET"}
KEY = {"aupr": "aupr", "auroc": "auroc", "f": "f_max"}
DS = [f"D{i}" for i in range(1, 14)]


def load(run, name):
    return json.load(open(os.path.join(run, name)))


def yn(b):
    return "yes" if b else "no"


def g(x, digits=3):
    return f"{x:.{digits}f}"


def sci(x):
    return "not found" if x is None else f"{x:.2e}".replace("e-0", "e-")


def facts(run, pv):
    """Every number the prose quotes, by name, from the run's own outputs."""
    dream, fig4, fig5, f16 = load(run, "dream.json"), load(run, "fig4.json"), load(run, "fig5.json"), load(run, "fig1_fig6.json")
    enr, t3, port, dens, claims = load(run, "enrich.json"), load(run, "table3.json"), load(run, "port_check.json"), load(run, "table2_density.json"), load(run, "claims.json")
    S, F = dream["summary"], {}
    for k, name in (("aupr", "aupr"), ("auroc", "auroc"), ("f_max", "f")):
        mm = S["main"][k]["mean"]
        F[f"main_{name}"] = g(mm["gecon"])
        F[f"main_{name}_minet_low"], F[f"main_{name}_minet_high"] = g(min(mm[m] for m in M[1:])), g(max(mm[m] for m in M[1:]))
        F[f"main_{name}_best"] = S["main"][k]["gecon_best_on"]
        F[f"main_{name}_lost"] = 13 - S["main"][k]["gecon_best_on"]
        F[f"paper_{name}"] = g(sum(float(pv["table2"][name][d]["gecon"]) for d in DS) / 13)
        for v, tag in (("log2 tau=5", "log"), ("standardised", "std"), ("eq7_printed", "eq7"), ("no_segments", "noseg"), ("tau=15", "tau15"), ("tau=25", "tau25"),
                       ("larger_support", "ls"), ("larger_support_no_angle_test", "lsna")):
            F[f"{tag}_{name}"], F[f"{tag}_{name}_best"] = g(S[v][k]["mean"]), S[v][k]["gecon_best_on"]
        ko = S["knockouts"][k]
        F[f"ko_{name}"], F[f"ko_{name}_best"] = g(ko["mean"]["gecon"]), ko["gecon_best_on"]
        F[f"ko_{name}_tau25"] = g(ko["mean"]["gecon tau=25"])
        F[f"ko_{name}_minet_low"], F[f"ko_{name}_minet_high"] = g(min(ko["mean"][m] for m in M[1:])), g(max(ko["mean"][m] for m in M[1:]))
        F[f"ko_{name}_lost"] = ", ".join(d for d in DS if d not in ko["gecon_best_datasets"]) or "none"
    F["chance_aupr"] = g(S["chance_aupr"])
    F["ko_cells_best"] = sum(S["knockouts"][k]["gecon_best_on"] for k in ("aupr", "auroc", "f_max"))
    F["main_cells_best"] = sum(S["main"][k]["gecon_best_on"] for k in ("aupr", "auroc", "f_max"))
    D = dream["datasets"]
    F["ko_printed_hits"] = sum(abs(float(pv["table2"][name][d]["gecon"]) - D[d]["knockouts"]["gecon"][k]) <= 0.005 + 1e-12
                               for d in DS for k, name in (("aupr", "aupr"), ("auroc", "auroc"), ("f_max", "f")))
    F["one_point_undirected"] = dens["one_point"]["undirected"]["most_datasets_for_one_convention"]
    F["one_point_directed"] = dens["one_point"]["directed"]["most_datasets_for_one_convention"]
    F["port_ko_corr_low"], F["port_ko_corr_high"] = g(port["knockouts_min_corr"], 2), g(port["knockouts_max_corr"], 2)
    # Fig. 4
    tb = [f for k in ("aupr", "auroc", "f") for f in fig4[k]["fields"] if f["observed"] is not None]
    F["fig4_bars"] = len(tb)
    F["fig4_bars_on_table"] = sum(abs(float(f["expected"]) - f["observed"]) <= 0.01 for f in tb)
    for k in ("aupr", "auroc", "f"):
        rf = [f for f in fig4[k]["run_fields"] if f["published_bar"] is not None]
        F[f"fig4_{k}_bars"], F[f"fig4_{k}_hits"] = len(rf), sum(abs(f["published_bar"] - f["ours"]) <= 0.01 for f in rf)
        F[f"fig4_{k}_outside"] = fig4[k]["ours_outside_published_limits"]
        pretty = lambda nm: f"{nm.split()[0]} {NAMES[nm.split()[1]]}"
        F[f"fig4_{k}_matching"] = ", ".join(pretty(x) for x in fig4[k]["bars_matching"]) or "none"
        F[f"fig4_{k}_gecon_hits"] = sum(x.endswith("gecon") for x in fig4[k]["bars_matching"])
        F[f"fig4_{k}_tallest_same"], F[f"fig4_{k}_tallest_n"] = sum(t["published"] == t["ours"] for t in fig4[k]["tallest"]), len(fig4[k]["tallest"])
        F[f"fig4_{k}_hidden"] = ", ".join(pretty(x) for x in fig4[k]["ours_hidden_by_legend"]) or "none"
    F["fig4_run_pixels"] = f"{100 * fig4['pixels_run_drawn']['score']:.0f}"
    # Fig. 5
    for m in ("aracne", "gecon"):
        r = [x for x in fig5["ratios"][m] if x is not None]
        F[f"fig5_{m}_scale"], F[f"fig5_{m}_ratio_low"], F[f"fig5_{m}_ratio_high"] = f"{fig5['scale'][m]:.2f}", f"{min(r):.1f}", f"{max(r):.1f}"
        F[f"fig5_{m}_growth_paper"], F[f"fig5_{m}_growth_ours"] = f"{fig5['growth_exponent'][m]['published']:.2f}", f"{fig5['growth_exponent'][m]['ours']:.2f}"
        F[f"fig5_{m}_outside"] = fig5["points_outside_published_limits"][m]
    F["fig5_mi_growth"] = f"{fig5['aracne_mi_step_only']['growth_exponent']:.2f}"
    F["fig5_mi_ratio_low"], F["fig5_mi_ratio_high"] = f"{min(fig5['aracne_mi_step_only']['ratios']):.0f}", f"{max(fig5['aracne_mi_step_only']['ratios']):.0f}"
    F["fig5_y_top"] = f"{fig5['axes']['y_limits'][1]:.0f}"
    F["fig5_ratio_3000"], F["fig5_ratio_250"] = f"{fig5['aracne_over_gecon']['3000']:.1f}", f"{fig5['aracne_over_gecon']['250']:.1f}"
    inp, tim = fig5["input"], load(run, "timing.json")
    for tag, key in (("rand", "random"), ("gnw", "gnw_simulated")):
        ge = inp[key]["growth_exponent"]
        F[f"fig5_{tag}_gecon_growth"], F[f"fig5_{tag}_aracne_growth"] = f"{ge['gecon']:.2f}", f"{ge['aracne']:.2f}"
        F[f"fig5_{tag}_dpi_growth"], F[f"fig5_{tag}_mi_growth"] = f"{ge['aracne_data_processing_step']:.2f}", f"{ge['aracne_mi_step']:.2f}"
        F[f"fig5_{tag}_ratio_250"], F[f"fig5_{tag}_ratio_3000"] = f"{inp[key]['aracne_over_gecon']['250']:.1f}", f"{inp[key]['aracne_over_gecon']['3000']:.1f}"
    for m in ("gecon", "aracne"):
        r = list(inp["time_on_gnw_over_random"][m].values())
        F[f"fig5_gnw_over_rand_{m}_low"], F[f"fig5_gnw_over_rand_{m}_high"] = f"{min(r):.2f}", f"{max(r):.2f}"
        sh = fig5["published_shape_quadratic"][m]
        F[f"fig5_{m}_shape_startup"], F[f"fig5_{m}_shape_resid"] = f"{sh['startup_s']:.1f}", f"{sh['largest_residual_s']:.1f}"
        F[f"fig5_{m}_shape_pred"], F[f"fig5_{m}_shape_over"] = f"{sh['predicted_at_3000_s']:.0f}" if m == "aracne" else f"{sh['predicted_at_3000_s']:.1f}", f"{sh['published_over_predicted_at_3000']:.1f}"
        F[f"fig5_{m}_shape_points"] = len(sh["fitted_on_sizes"])
    F["fig5_gnw_faster"] = yn(inp["gnw_simulated"]["gecon_faster_at_every_size"])
    F["fig5_mi_fit_resid"] = f"{fig5['published_aracne_against_ours_mi_step']['largest_residual_s']:.1f}"
    F["fig5_whole_fit_resid"] = f"{fig5['published_aracne_against_ours_whole']['largest_residual_s']:.1f}"
    F["fig5_cpu"], F["fig5_gecon_growth_six"] = tim["cpu"], f"{inp['random']['growth_exponent']['gecon']:.2f}"
    F["fig5_hits"] = sum(abs(float(f["expected"]) - f["observed"]) <= fig5["read_tolerance_s"] for f in fig5["fields"])
    F["fig5_fields"] = len(fig5["fields"])
    # Fig. 1
    for k in ("shifting", "scaling"):
        pt = f16["fig1"][k]["pattern_test_by_tau"]
        F[f"fig1_{k}_connected_taus"] = sum(v["all_pairs_positive"] for v in pt.values())
        F[f"fig1_{k}_moved"] = sum(int(v["connected_with_one_value_moved_by_one_unit"].split()[0]) for v in pt.values())
        F[f"fig1_{k}_theta04"] = yn(pt["20"]["all_pairs_positive_at_theta_0.4"])
        F[f"fig1_{k}_score"] = f"{100 * f16['fig1'][k]['score']:.1f}"
        F[f"fig1_{k}_control"] = f"{100 * max(c['score'] for c in f16['fig1'][k]['controls']):.1f}"
        cs = {c["name"]: c["score"] for c in f16["fig1"][k]["controls"]}
        F[f"fig1_{k}_unit"], F[f"fig1_{k}_amp"] = f"{100 * cs['each value +1 unit']:.0f}", f"{100 * max(cs['amplitude x1.05'], cs['amplitude x0.95']):.0f}"
    sc = f16["fig1"]["scaling"]["values"]
    F["fig1_g2_over_g3"], F["fig1_g1_over_g2"] = f"{sum(sc['G2']) / sum(sc['G3']):.2f}", f"{sum(sc['G1']) / sum(sc['G2']):.2f}"
    F["fig1_g2_over_g3_each"] = ", ".join(f"{a / b:.1f}" for a, b in zip(sc["G2"], sc["G3"]))
    F["fig1_g1_over_g2_each"] = ", ".join(f"{a / b:.1f}" for a, b in zip(sc["G1"], sc["G2"]))
    F["fig1_shifting_supports"] = ", ".join(f"{p} {v:g}" for p, v in f16["fig1"]["shifting"]["pattern_test_by_tau"]["20"]["total_support"].items())
    # Fig. 6
    for k, p in f16["fig6"].items():
        F[f"fig6{k}_genes"], F[f"fig6{k}_score"] = p["genes"], f"{100 * p['score']:.0f}"
        rs = p["random_sets"]  # the wrong-input control: random gene sets of the module's size
        F[f"fig6{k}_random_low"], F[f"fig6{k}_random_high"], F[f"fig6{k}_random_draws"] = f"{100 * rs['min']:.0f}", f"{100 * rs['max']:.0f}", rs["draws"]
        F[f"fig6{k}_random_p95"], F[f"fig6{k}_random_share"] = f"{100 * rs['p95']:.0f}", f"{100 * rs['share_scoring_at_least_ours']:.0f}"
        nm = [c for c in p["controls"] if c["kind"] == "near_miss"]
        F[f"fig6{k}_near_low"], F[f"fig6{k}_near_high"] = (f"{100 * min(c['score'] for c in nm):.0f}", f"{100 * max(c['score'] for c in nm):.0f}") if nm else ("-", "-")
        if nm:
            bn = max(nm, key=lambda c: c["score"])
            F[f"fig6{k}_near_best_shared"], F[f"fig6{k}_near_best"] = bn["genes_shared_with_ours"], bn["name"]
        F[f"fig6{k}_both_settings"], F[f"fig6{k}_settings"] = p["settings_with_both_signs"], p["settings_with_a_module"]
        F[f"fig6{k}_neg"], F[f"fig6{k}_pos"] = p["sign_counts"]["negative_edges"], p["sign_counts"]["positive_edges"]
        F[f"fig6{k}_raw_neg"], F[f"fig6{k}_raw_largest"] = p["not_standardised"]["negative_edges"], p["not_standardised"]["largest"]
        F[f"fig6{k}_labels"], F[f"fig6{k}_labels_read"], F[f"fig6{k}_labels_in_data"] = len(p["legible_in_module"] or []), len(p["legible_labels"] or []), len(p["legible_in_data"] or [])
        F[f"fig6{k}_outside"], F[f"fig6{k}_points"] = p["points_outside_published_limits"], p["points"]
        F[f"fig6{k}_dataset_genes"] = p["genes_in_dataset"]
        F[f"fig6{k}_grid_sizes"] = f"{min(r['genes'] for r in p['grid'])} to {max(r['genes'] for r in p['grid'])}"
        if p.get("labels_p_hypergeometric") is not None:
            F[f"fig6{k}_labels_chance"], F[f"fig6{k}_labels_p"] = f"{p['labels_expected_by_chance']:.1f}", f"{p['labels_p_hypergeometric']:.2g}"
        best = max((r for r in p["grid"] if r["genes"]), key=lambda r: r["labels"])
        F[f"fig6{k}_most_labels"], F[f"fig6{k}_most_labels_genes"] = best["labels"], best["genes"]
        F[f"fig6{k}_most_labels_setting"] = f"tau {best['tau']:g}, theta {best['theta']:g}"
    a6 = f16["fig6"]["a"]
    sb, sq = a6["subset"], a6["label_sequences"]
    F["fig6a_labels"], F["fig6a_labels_first"], F["fig6a_labels_last_row"] = sb["legible_labels"], sb["legible_among_first_rows"], sb["last_row_of_a_legible_label"]
    F["fig6a_labels_variable"], F["fig6a_labels_chance"], F["fig6a_rows_in_file"] = sb["legible_among_277_most_variable_probes"], f"{sb['legible_expected_among_277_rows_by_chance']:g}", f"{sb['rows_in_file']:,}"
    F["fig6a_range_low"], F["fig6a_range_high"] = f"{sb['value_range'][0]:.2f}", f"{sb['value_range'][1]:.2f}"
    F["fig6a_labels_in_module"] = len(a6["legible_in_module"])
    F["fig6a_seq_share"], F["fig6a_seq_rows"], F["fig6a_seq_chance"] = sq["sharing_one_sequence_or_its_mirror"], sq["rows_with_that_sequence"], f"{sq['chance_all_share_it']:.0e}".replace("e-0", "e-")
    F["fig6a_seq"] = ", ".join(sq["sequence"])
    for tag, v in zip(("def3raw", "eq10std", "eq10raw", "eq10noangle"), a6["variants"].values()):
        F[f"fig6a_{tag}_genes"], F[f"fig6a_{tag}_labels"], F[f"fig6a_{tag}_score"] = v["genes"], v["labels"], f"{100 * v['score']:.0f}"
        F[f"fig6a_{tag}_random_high"], F[f"fig6a_{tag}_random_p95"] = f"{100 * v['random_sets_of_that_size']['max']:.0f}", f"{100 * v['random_sets_of_that_size']['p95']:.0f}"
        F[f"fig6a_{tag}_covered"], F[f"fig6a_{tag}_neg"] = f"{100 * v['published_near_ours']:.0f}", v["negative_edges"]
        F[f"fig6a_{tag}_labels_p"] = f"{v['labels_p_hypergeometric']:.0e}".replace("e-0", "e-")
    F["fig6_both_panels"] = sum(p["both_signs"] for p in f16["fig6"].values())
    F["fig6_both_names"] = ", ".join(k for k, p in f16["fig6"].items() if p["both_signs"]) or "none"
    F["fig6_raw_neg_panels"] = sum(p["not_standardised"]["negative_edges"] > 0 for p in f16["fig6"].values())
    lp = f16["fig6"]["a"]["legible_probes"]
    F["fig6a_probe_score"] = f"{100 * lp['score']:.0f}"
    F["fig6a_probe_random_low"], F["fig6a_probe_random_high"] = f"{100 * min(lp['random_probe_sets']):.0f}", f"{100 * max(lp['random_probe_sets']):.0f}"
    F["fig6a_labels_whole"] = len(f16["fig6"]["a"].get("legible_in_whole_dataset") or [])
    dv = f16["fig6"]["d"]["variants"]
    F["fig6d_labels_alone"], F["fig6d_inverted"] = f"{100 * dv['the legible label genes alone']['score']:.0f}", f"{100 * dv['green/red instead of red/green (profiles inverted)']['score']:.0f}"
    F["fig6d_theta09"], F["fig6d_theta09_genes"] = f"{100 * dv['theta 0.9 (all six edges must match)']['score']:.0f}", dv["theta 0.9 (all six edges must match)"]["genes"]
    om = dv["another module (the best-scoring of the modules at tau 20, theta 0.9; chosen by its score)"]
    F["fig6d_other_genes"], F["fig6d_other_score"], F["fig6d_other_labels"] = om["genes"], f"{100 * om['score']:.0f}", om["labels"]
    F["fig6d_other_random_low"], F["fig6d_other_random_high"] = f"{100 * min(om['random_sets_of_that_size']):.0f}", f"{100 * max(om['random_sets_of_that_size']):.0f}"
    F["fig6d_other_next"] = f"{100 * max(x['score'] for x in om['other_modules_at_that_setting']):.0f}"
    F["fig6d_raw"] = f"{100 * dv['log2 ratios, not standardised']['score']:.0f}"
    F["spo_genes"], F["spo_all"] = t3["Yeast Sporulation"]["genes"], t3["Yeast Sporulation"]["genes_in_file"]
    F["thaliana_genes"], F["thaliana_samples"] = t3["Thaliana"]["genes"], t3["Thaliana"]["samples"]
    # Tables 4 and 5
    for t in ("table4", "table5"):
        F[f"{t}_found"], F[f"{t}_tested"], F[f"{t}_rows"] = sum(r["found"] == "yes" for r in enr[t]), sum(r["found"] is not None for r in enr[t]), len(enr[t])
        for th, v in enr["theta_sensitivity_found"].items():
            F[f"{t}_found_theta{th.replace('.', '')}"] = v[t]
    tm = enr["thaliana_mapping"]
    F["thaliana_mapped"], F["thaliana_ambiguous"], F["thaliana_unmatched"] = tm["mapped_to_one_locus"], tm["name_of_several_loci"], tm["name_not_in_annotation_file"]
    g8 = enr["datasets"]["GDS825"]
    F["gds825_annotated"], F["gds825_modules"] = g8["annotated"], len(g8["modules"])
    F["gds825_enriched"] = sum(bool(m["significant"]) for m in g8["modules"])
    te = enr["theta_modules_enriched"]
    F["modules_enriched_by_theta"] = "; ".join(f"{d} " + ", ".join(f"{te[t][d][0]} of {te[t][d][1]}" for t in ("0.7", "0.8", "0.9")) for d in te["0.8"])
    for t in ("0.7", "0.8", "0.9"):
        F[f"datasets_enriched_theta{t.replace('.', '')}"] = sum(v[0] > 0 for v in te[t].values())
    F["datasets_tested"] = len(te["0.8"])
    rows = {(tab, r["dataset"], r["term"]): (i, r) for tab in ("table4", "table5") for i, r in enumerate(enr[tab])}
    for tag, key in (("spor", ("table4", "Sporulation", "cytosolic ribosome")), ("ky", ("table4", "Yeast KY", "cytosolic ribosome")), ("ky5", ("table5", "Yeast KY", "cytosolic ribosome"))):
        i, r = rows[key]
        F[f"q_{tag}"], F[f"p_{tag}"], F[f"pg_{tag}"] = sci(r.get("our_q")), sci(r.get("our_p")), sci(r.get("our_p_genome_background"))
        F[f"q_{tag}_paper"] = r["paper_value"]
        F[f"q_{tag}_module"], F[f"q_{tag}_in_module"], F[f"q_{tag}_in_dataset"] = r.get("our_module_genes"), r.get("term_genes_in_module"), r.get("term_genes_in_dataset")
        for t in ("0.7", "0.9"):
            F[f"q_{tag}_theta{t.replace('.', '')}"] = sci(enr["theta_sensitivity_q"][t][key[0]][i])
    pm = enr["datasets"]["GDS3702"]["paper_modules"]
    for name, v in pm.items():
        F[f"gds3702_m{name}_named"], F[f"gds3702_m{name}_in_data"], F[f"gds3702_m{name}_together"] = v["genes_named"], v["in_our_genes"], v["most_in_one_module"]
        F[f"gds3702_m{name}_pairs"], F[f"gds3702_m{name}_connected"] = v["pairs"], v["pairs_connected"]
        for t in ("0.7", "0.9"):
            F[f"gds3702_m{name}_together_theta{t.replace('.', '')}"] = enr["theta_paper_modules"][t]["GDS3702"][name]["most_in_one_module"]
    F["gds3702_named"], F["gds3702_named_in_data"] = sum(v["genes_named"] for v in pm.values()), sum(v["in_our_genes"] for v in pm.values())
    pr = enr["paper_rule"]["GDS3702"]
    F["gds3702_rows_in_file"], F["gds3702_last_named_row"] = f"{pr['rows_in_file']:,}", pr["last_row_of_a_named_gene"]
    F["gds3702_named_in_file"] = sum(v["in_file"] for v in pr["modules"].values())
    F["gds3702_seq_chance"] = f"{100 * pr['chance_two_rows_share_a_sequence']:.1f}"
    F["gds3702_single_modules"] = pr["single_support"]["modules"]
    for name, v in pr["modules"].items():
        F[f"gds3702_m{name}_in_file"], F[f"gds3702_m{name}_seq"], F[f"gds3702_m{name}_seq_rows"] = v["in_file"], v["sharing_one_sequence_or_its_mirror"], v["rows_with_that_sequence_among_first_3000"]
        F[f"gds3702_m{name}_seq_rows_1000"] = v["rows_with_that_sequence_among_first_1000"]
        F[f"gds3702_m{name}_single"], F[f"gds3702_m{name}_single_size"] = v["together_by_single_support"], v["size_of_that_module"]
        F[f"gds3702_m{name}_variable"] = enr["subset_sensitivity"]["paper_modules"][name]["in_our_genes"]
    F["gds3702_named_variable"] = sum(v["in_our_genes"] for v in enr["subset_sensitivity"]["paper_modules"].values())
    fb, sv = enr["found_by_dataset"], enr["subset_sensitivity"]["found"]
    F["found_gds3702"], F["found_gds3702_variable"] = f"{fb['table4']['GDS3702']} (Table 4) and {fb['table5']['GDS3702']} (Table 5)", f"{sv['table4']['GDS3702']} and {sv['table5']['GDS3702']}"
    F["found_gds958"], F["found_gds958_variable"] = f"{fb['table4']['GDS958']} and {fb['table5']['GDS958']}", f"{sv['table4']['GDS958']} and {sv['table5']['GDS958']}"
    F["found_gds825"], F["found_gds825_variable"] = fb["table5"]["GDS825"], sv["table5"]["GDS825"]
    for tag, v in zip(("eq10std", "eq10raw"), enr["rule_sensitivity"].values()):
        F[f"found_{tag}_table4"], F[f"found_{tag}_table5"] = v["found"]["table4"], v["found"]["table5"]
        F[f"enriched_{tag}_datasets"] = sum(x[0] > 0 for x in v["modules_enriched"].values())
        F[f"largest_{tag}_gds3702"] = f"{v['largest_module']['GDS3702']:,}"
    norm = load(run, "normalisation.json")
    F["norm_log_edges"], F["norm_pairs"], F["norm_std_edges"] = f"{norm['log']['edges_theta_0.6']:,}", f"{norm['log']['pairs']:,}", f"{norm['normalised']['edges_theta_0.6']:,}"
    prof = load(run, "profiles.json")
    F["fig7_stroke_low"], F["fig7_stroke_high"], F["fig7_stroke_drawn"] = f"{min(prof['fig7']['published_stroke_px']):g}", f"{max(prof['fig7']['published_stroke_px']):g}", prof["fig7"]["drawn_stroke_px"]
    F["fig2_score"], F["fig3_score"] = f"{100 * prof['fig2']['combined']['score']:.0f}", f"{100 * prof['fig3']['combined']['score']:.0f}"
    F["terms_found"], F["terms_tested"] = F["table4_found"] + F["table5_found"], F["table4_tested"] + F["table5_tested"]
    me, mt = claims["ours"]["modules_enriched"], claims["ours"]["modules_total"]
    F["modules_enriched"] = "; ".join(f"{d} {me[d]} of {mt[d]}" for d in me)
    return {k: str(v) for k, v in F.items()}


def fill(obj, F):
    """Replace {{name}} in every string of obj by the run's number of that name."""
    if isinstance(obj, str):
        def sub(m):
            if m.group(1) not in F:
                raise SystemExit(f"results_notes.json names {{{{{m.group(1)}}}}}, which build_results.py does not compute")
            return F[m.group(1)]
        return re.sub(r"\{\{(\w+)\}\}", sub, obj)
    if isinstance(obj, list):
        return [fill(x, F) for x in obj]
    if isinstance(obj, dict):
        return {k: fill(v, F) for k, v in obj.items()}
    return obj


def claim_results(items, notes_claims):
    """The result of each claim, from the fields of the items it rests on. Rules: 'all': holds when every
    yes/no field of its test items is yes, fails when none is, else partly."""
    by = {i["id"]: i for i in items}
    out = []
    for c in notes_claims:
        fields = [f for iid in c["test_items"] for f in by[iid]["values"]["fields"]]
        yes = sum(f["observed"] == f["expected"] for f in fields)
        result = "holds" if yes == len(fields) else "fails" if yes == 0 else "partly"
        out.append({"id": c["id"], "text": c["text"], "where": c["where"], "items": c["items"],
                    "test": f"{c['test']} {yes} of {len(fields)} hold.", "result": result})
    return out


def main():
    run, notes_p, paper_p, out = sys.argv[1:5]
    notes = json.load(open(notes_p))
    F = facts(run, json.load(open(paper_p)))
    # items whose observed values come from the paper itself (its tables, or values read off its figures), not from our run
    F["paper_itself_items"], F["items_total"] = str(sum(bool(n.get("paper_against_itself")) for n in notes["items"].values())), str(len(notes["items"]))
    notes = fill(notes, F)
    pv = json.load(open(paper_p))
    t2 = pv["table2"]
    dream, prof, fig4, fig5 = load(run, "dream.json"), load(run, "profiles.json"), load(run, "fig4.json"), load(run, "fig5.json")
    f16 = load(run, "fig1_fig6.json")
    enr, claims, t3, norm = load(run, "enrich.json"), load(run, "claims.json"), load(run, "table3.json"), load(run, "normalisation.json")
    port, pkg, meta = load(run, "port_check.json"), load(run, "package.json"), load(run, "datasets.json")
    D = dream["datasets"]
    items = []
    for iid, n in notes["items"].items():
        it = {"id": iid}
        for k in ("label", "kind", "source", "method", "assumptions", "outputs", "review", "layout", "note", "paper_against_itself", "superseded_review"):
            if k in n:
                it[k] = copy.deepcopy(n[k])
        if "cause" in n:
            it["cause"] = copy.deepcopy(n["cause"])
        if "cause_ref" in n:
            it["cause"] = copy.deepcopy(notes["causes"][n["cause_ref"]])
        fields = None
        if iid.startswith("fig1.") or (iid.startswith("fig6.") and n["method"] == "pixels"):
            fig, panel = iid.split(".")
            p = f16[fig][panel]
            it["pixels"] = {"tolerance_px": 2, "dpi": "1200 px wide (publisher original)",
                            "published_near_ours": p["published_near_ours"], "ours_near_published": p["ours_near_published"],
                            "threshold": n["threshold"], "controls": p["controls"]}
            if fig == "fig6":
                it["pixels"]["module"] = {"rule": p["rule"], "setting": p["setting"], "genes": p["genes"], "genes_in_dataset": p["genes_in_dataset"],
                                          "grid": [{k: v for k, v in r.items() if k != "members"} for r in p["grid"]]}
                it["pixels"]["points_outside_published_limits"] = {"outside": p["points_outside_published_limits"], "points": p["points"],
                                                                   "y_range_of_ours": p["y_range_of_ours"]}
                it["pixels"]["envelope"] = p["envelope"]
                it["pixels"]["random_sets"] = {k: v for k, v in p["random_sets"].items() if k != "scores"}
                if p.get("legible_labels"):
                    it["pixels"]["legible_labels"] = {"in_our_module": len(p["legible_in_module"]), "in_dataset": len(p["legible_in_data"]),
                                                      "read": len(p["legible_labels"]), "expected_by_chance": p["labels_expected_by_chance"],
                                                      "p_hypergeometric": p["labels_p_hypergeometric"]}
                if p.get("variants"):
                    it["pixels"]["variants"] = p["variants"]
            it["outputs"] = [f"figure-reproduction/output/figures/{fig}_ours.png", f"figure-reproduction/output/figures/{fig}_overlay.png"]
        elif iid == "fig6.networks":
            fields = [{"name": f"Fig. 6{k}: legible gene labels of the network panel that are in our module", "expected": str(len(p["legible_labels"])),
                       "observed": str(len(p["legible_in_module"]))} for k, p in f16["fig6"].items() if p.get("legible_labels")]
            it["ours"] = {k: {"dataset": p["dataset"], "labels_read": p["legible_labels"], "in_our_data": len(p["legible_in_data"]), "in_our_module": p["legible_in_module"],
                              "module_genes": p["genes"], "expected_by_chance": p["labels_expected_by_chance"], "p_hypergeometric": p["labels_p_hypergeometric"],
                              "edge_signs_in_our_module": p["sign_counts"]} for k, p in f16["fig6"].items() if p.get("legible_labels")}
        elif iid == "text.fig1_patterns":
            fields = [{"name": f"GeCON connects all three {k} genes positively (theta 0.5, tau 20)", "expected": "yes",
                       "observed": yn(f16["fig1"][k]["all_pairs_positive"])} for k in ("shifting", "scaling")]
            it["ours"] = {k: {"pos": f16["fig1"][k]["supports_pos"], "neg": f16["fig1"][k]["supports_neg"],
                              "by_tau": f16["fig1"][k]["pattern_test_by_tau"]} for k in ("shifting", "scaling")}
        elif iid in ("fig2", "fig3", "fig7"):
            p = prof[iid]
            it["pixels"] = {"tolerance_px": p["tolerance_px"], "dpi": "1200 px wide (publisher original)",
                            "published_near_ours": p["combined"]["published_near_ours"], "ours_near_published": p["combined"]["ours_near_published"],
                            "threshold": n["threshold"], "controls": p["controls"], "axes": p["mapping"]}
            it["outputs"] = [f"figure-reproduction/output/figures/{iid}_ours.png", f"figure-reproduction/output/figures/{iid}_overlay.png"]
        elif iid == "fig4.table2":  # the paper against itself: the published bars against the paper's Table 2
            fields = [{"name": f"{key.upper()} {f['name']}", "expected": f["expected"], "observed": f["observed"]}
                      for key in ("aupr", "auroc", "f") for f in fig4[key]["fields"] if f["observed"] is not None]
            it["outputs"] = ["figure-reproduction/output/figures/fig4_table.png"]
            it["note"] = "D11's GeCON bar is hidden by the legend in all three panels and has no field."
        elif iid.startswith("fig4."):  # our run's bars against the published bars
            key = iid.split(".")[1]
            fields = [{"name": f["name"], "expected": f"{f['published_bar']:g}", "observed": f["ours"]} for f in fig4[key]["run_fields"] if f["published_bar"] is not None]
            it["outputs"] = ["figure-reproduction/output/figures/fig4_ours.png", "figure-reproduction/output/figures/fig4_overlay.png"]
            fields += [{"name": f"{t['dataset']}: the method with the tallest bar", "expected": NAMES[t["published"]], "observed": NAMES[t["ours"]]} for t in fig4[key]["tallest"]]
            it["note"] = (f"Of the {F[f'fig4_{key}_bars']} bar heights, those within 0.01 of the published bar: {F[f'fig4_{key}_matching']} "
                          f"({F[f'fig4_{key}_gecon_hits']} of them a GeCON bar). The tallest bar is the same method's in {F[f'fig4_{key}_tallest_same']} of the "
                          f"{F[f'fig4_{key}_tallest_n']} datasets where all four published bars can be read. D11's published GeCON bar is hidden by the legend and has no field; "
                          f"bars of ours that end behind the legend, cut at its edge in both pictures: {F[f'fig4_{key}_hidden']}. The paper's bars are its Table 2 (item fig4.table2).")
            it["ours_hidden_by_legend"] = fig4[key]["ours_hidden_by_legend"]
            it["points_outside_published_limits"] = {"outside": fig4[key]["ours_outside_published_limits"], "points": 52, "y_limits": fig4[key]["y_limits"]}
        elif iid == "fig5":
            fields = fig5["fields"]
            it["outputs"] = ["figure-reproduction/output/figures/fig5_ours.png", "figure-reproduction/output/figures/fig5_overlay.png"]
            it["measured"] = {"ours_seconds": fig5["ours"], "published_read": fig5["published"], "scale_to_paper": fig5["scale"],
                              "input": fig5["input"], "published_shape_quadratic": fig5["published_shape_quadratic"],
                              "published_aracne_against_ours_mi_step": fig5["published_aracne_against_ours_mi_step"],
                              "published_aracne_against_ours_whole": fig5["published_aracne_against_ours_whole"],
                              "published_over_ours": fig5["ratios"], "growth_exponent": fig5["growth_exponent"],
                              "aracne_mi_step_only": fig5["aracne_mi_step_only"], "aracne_over_gecon": fig5["aracne_over_gecon"]}
            it["points_outside_published_limits"] = {**fig5["points_outside_published_limits"], "points_per_method": 6, "y_limits": fig5["axes"]["y_limits"]}
        elif iid == "fig7.values":
            fv = prof["fig7_values"]
            fields = [{"name": "angle, edge 1", "expected": "138", "observed": f"{fv['angles'][0]:.4f}"},
                      {"name": "angle, edge 2", "expected": "52", "observed": f"{fv['angles'][1]:.4f}"},
                      {"name": "regulation, edge 1", "expected": "-1", "observed": str(fv["regulation"][0])},
                      {"name": "regulation, edge 2", "expected": "1", "observed": str(fv["regulation"][1])}]
        elif iid == "table1":
            fields = [{"name": f"{d} {net} size", "expected": str(size), "observed": str(meta[d]["genes"])} for d, ch, net, size in pv["table1"]]
        elif iid.startswith("table2."):
            key = iid.split(".")[1]
            fields = [{"name": f"{d} {NAMES[m]}", "expected": t2[key][d][m], "observed": round(D[d][m][KEY[key]], 4)} for d in DS for m in M]
        elif iid == "table3":
            fields = []
            for name, genes, samples in pv["table3"]:
                ours = t3.get(name) or t3.get(name.replace(" (Subset)", ""))
                if not ours:
                    continue
                fields.append({"name": f"{name} genes", "expected": genes, "observed": str(ours["genes"])})
                fields.append({"name": f"{name} samples", "expected": samples, "observed": str(ours["samples"])})
            it["ours"] = t3
        elif iid in ("table4", "table5"):
            fields = [{"name": f"{r['dataset']} module {r['module']}: {r['term']}", "expected": "yes", "observed": r["found"],
                       **({"our_q": r["our_q"]} if r.get("our_q") is not None else {})}
                      for r in enr[iid] if r["found"] is not None]
            it["not_tested"] = sorted({r["dataset"] for r in enr[iid] if r["found"] is None})
        elif iid == "text.module_values":
            rows = {(tab, r["dataset"], r["term"]): r for tab in ("table4", "table5") for r in enr[tab]}
            sp, ky, ky5 = rows[("table4", "Sporulation", "cytosolic ribosome")], rows[("table4", "Yeast KY", "cytosolic ribosome")], rows[("table5", "Yeast KY", "cytosolic ribosome")]
            # compared as log10: a value such as 1.11E-47 read as a plain number would agree with anything below 0.005
            lg = lambda x: None if x is None else round(math.log10(float(x)), 2)
            fields = [{"name": f"{ds}, cytosolic ribosome: log10 of the {what} value ({tab}; the paper prints {r_['paper_value']}, ours is {sci(r_.get(key))})",
                       "expected": f"{lg(r_['paper_value']):.2f}", "observed": lg(r_.get(key))}
                      for ds, what, tab, r_, key in (("Sporulation", "Q", "Table 4", sp, "our_q"), ("Yeast KY", "Q", "Table 4", ky, "our_q"), ("Yeast KY", "p", "Table 5", ky5, "our_p"))]
            it["ours"] = {"Sporulation": sp, "Yeast KY, Table 4": ky, "Yeast KY, Table 5": ky5}
        elif iid == "text.gds3702_modules":
            pm = enr["datasets"]["GDS3702"]["paper_modules"]
            fields = [{"name": f"GDS3702 module {k}: genes named in the text that share one module of ours", "expected": str(v["genes_named"]), "observed": str(v["most_in_one_module"])}
                      for k, v in pm.items()]
            it["ours"] = {"theta 0.8": pm, "other theta": {t: v["GDS3702"] for t, v in enr["theta_paper_modules"].items() if t != "0.8"}}
        elif iid == "text.fig1_ratio":
            sc = f16["fig1"]["scaling"]["values"]
            fields = [{"name": "G2 over G3 (sum of the five values read off the scaling panel)", "expected": "3", "observed": round(sum(sc["G2"]) / sum(sc["G3"]), 2)},
                      {"name": "G1 over G2", "expected": "3", "observed": round(sum(sc["G1"]) / sum(sc["G2"]), 2)}]
            it["ours"] = {"values_read": sc}
        elif iid == "text.complexity":
            ge = fig5["input"]
            fields = [{"name": "growth exponent of GeCON's run time in the number of genes (250 to 3000 genes)", "expected": "2",
                       "observed": ge["random"]["growth_exponent"]["gecon"]}]
            it["ours"] = {"growth_exponent_random_input": ge["random"]["growth_exponent"]["gecon"], "growth_exponent_gnw_input": ge["gnw_simulated"]["growth_exponent"]["gecon"]}
        elif iid == "text.fig6_patterns":
            fields = [{"name": f"Fig. 6{k} ({p['dataset']}): our module holds positive and negative edges", "expected": "yes", "observed": yn(p["both_signs"])}
                      for k, p in f16["fig6"].items()]
            it["ours"] = {k: {"edge_signs": p["sign_counts"], "settings_with_both_signs": p["settings_with_both_signs"],
                              "settings_with_a_module": p["settings_with_a_module"], "not_standardised": p["not_standardised"]} for k, p in f16["fig6"].items()}
        elif iid == "text.arithmetic":
            a = claims["arithmetic"]

            same = lambda rows: sum(f["expected"] == f["observed"] for f in rows)
            av, im, avt, imt = a["average"], a["improvement_from_rows"], a["average_truncated"], a["improvement_from_rows_truncated"]
            passed = same(avt) == len(avt) and same(imt) == len(imt)
            it["check"] = {"passed": passed, "detail": (
                f"Table 2's last rows are cut off after the printed digit, not rounded: with the digits cut off, {same(avt)} of the {len(avt)} "
                f"averages and {same(imt)} of the {len(imt)} improvements (computed from the unrounded row means) equal the printed values; "
                f"rounded to the nearest digit, {same(av)} of {len(av)} and {same(im)} of {len(im)} do, every miss one unit above the printed value. "
                f"From the printed averages {same(a['improvement_from_printed_averages'])} of 9 improvements come back. "
                "Two sentences of the text do not follow from the table: "
                "items text.all_cases and text.200_times.")}
            it["arithmetic"] = a
        elif iid == "text.all_cases":
            nb = sum(len(v) for v in claims["arithmetic"]["gecon_best"].values())
            fields = [{"name": "GeCON best in every dataset-score cell of Table 2", "expected": "yes", "observed": yn(nb == 0)}]
            it["paper_table"] = {"cells_where_gecon_is_not_best": claims["arithmetic"]["gecon_best"], "cells": 39}
        elif iid == "text.200_times":
            fields = [{"name": "GeCON's mean AUPR over ARACNE's, as a factor", "expected": "200",
                       "observed": round(claims["arithmetic"]["aupr_times"]["aracne"], 2)}]
            it["paper_table"] = {"factor_over": claims["arithmetic"]["aupr_times"]}
        elif iid == "text.outperforms":
            o = claims["ours"]["gecon_best"]
            fields = [{"name": f"GeCON best on every dataset, {k.upper()}", "expected": "yes", "observed": yn(len(o[k]) == 13)} for k in ("aupr", "auroc", "f")]
            it["ours"] = {f"datasets where GeCON is best, {k}": o[k] for k in o}
        elif iid == "text.improvement":
            imp = claims["ours"]["improvement"]
            fields = [{"name": f"{k.upper()} over {NAMES[m]} (%)", "expected": t2["improvement_percent"][k][m], "observed": imp[k][m]} for k in ("aupr", "auroc", "f") for m in M[1:]]
        elif iid == "text.d6":
            d6 = claims["ours"]["d6"]
            fields = [{"name": "AUPR", "expected": ".84", "observed": d6["aupr"]}, {"name": "AUROC", "expected": ".78", "observed": d6["auroc"]},
                      {"name": "F0.5", "expected": ".86", "observed": d6["f"]}]
        elif iid == "text.fig2_negative":
            fields = [{"name": "GeCON gives the pair sign -1 (theta 0.5, tau 20)", "expected": "yes", "observed": yn(claims["ours"]["fig2_negative"])}]
        elif iid == "text.fig3_mixed":
            fields = [{"name": "YBL002W and YBL003C positive", "expected": "yes", "observed": yn(claims["ours"]["fig3_002_003_positive"])},
                      {"name": "YBL006W negative to both", "expected": "yes", "observed": yn(claims["ours"]["fig3_006_inverted"])}]
        elif iid == "text.faster":
            fields = [{"name": "GeCON faster than ARACNE at every size", "expected": "yes", "observed": yn(all(fig5["faster"].values()))}]
            fields.append({"name": "GeCON faster than ARACNE at every size, on GNW-simulated expression", "expected": "yes",
                           "observed": yn(all(fig5["faster_on_gnw_simulated"].values()))})
            it["ours"] = {"aracne_over_gecon_random_input": fig5["input"]["random"]["aracne_over_gecon"],
                          "aracne_over_gecon_gnw_input": fig5["input"]["gnw_simulated"]["aracne_over_gecon"]}
        elif iid == "text.normalisation":
            fields = [{"name": "same network on log and normalised Yeast KY (theta 0.6)", "expected": "yes",
                       "observed": yn(norm["log"]["edges_theta_0.6"] == norm["normalised"]["edges_theta_0.6"])}]
        elif iid == "text.modules":
            me = claims["ours"]["modules_enriched"]
            mt = claims["ours"]["modules_total"]
            fields = [{"name": f"{d}: a module with a GO term at Q < 0.05", "expected": "yes", "observed": yn(me[d] > 0)} for d in me]
            it["ours"] = {d: f"{me[d]} of {mt[d]} modules enriched" for d in me}
            it["ours_by_theta"] = enr["theta_modules_enriched"]
        elif iid == "port.gnw":
            it["check"] = {"passed": port["passed"], "detail": (
                f"All 10 DREAM4 networks: gold standards from the network files equal the released ones; the port's wild-type "
                f"steady state tracks the released wild type with log correlation {port['min_corr']:.2f} to {port['max_corr']:.2f}; "
                f"its steady-state knockouts track the released ones on the two size-10 networks compared ({port['knockouts_min_corr']:.2f} to {port['knockouts_max_corr']:.2f})")}
        elif iid == "package":
            it["check"] = {"passed": pkg["passed"], "detail": pkg.get("detail", "")}
        if fields is not None:
            v = {"fields": fields}
            if "tolerance" in n:
                v["tolerance"] = n["tolerance"]
            exc = n.get("exceptions", []) + it.pop("values_exceptions", [])
            if exc:
                v["exceptions"] = exc
            it["values"] = v
        items.append(it)
    res = {"schema": "paper2repro/results/v1", "paper": notes["paper"],
           "run": {**notes["run"],
                   "inputs": json.load(open(sys.argv[sys.argv.index("--inputs") + 1])) if "--inputs" in sys.argv else []},
           "session": notes["session"], "skill": notes["skill"], "items": items,
           "claims": claim_results(items, notes["claims"])}
    json.dump(res, open(out, "w"), indent=1)
    json.dump({**notes["page"], "facts": F}, open(os.path.join(run, "page.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
