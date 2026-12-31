"""Compare our run with every value the paper and its archived website print.

Usage: compare.py PUBLISHED_DIR ANALYSIS_JSON VARIANTS_DIR OUT_JSON [--csv tables.csv]

PUBLISHED_DIR holds published_values.json and gene_sets.json (extract_published.py); ANALYSIS_JSON is the main
run of analyze.py; VARIANTS_DIR holds analysis_<variant>.json, the same analysis with one setting changed.

Writes comparison.json:
  items       one block of fields ({name, expected, observed[, tolerance]}) for each item of results.json
  hypotheses  what each tested reading of an unstated setting does to the comparison
  sensitivity our step 4 fed the website's own gene lists: a test of a cause, never a result
  facts       the numbers the notes cite

A p-value is compared the way it is printed. Table 1, Web Table A and Table 2 print only the exponent
("GTAAACA (-23)" for x times 10^-23), so ours is floor(log10 p). The website's spreadsheet prints four digits,
the text one digit; ours is held to half a unit of the last printed digit.
"""
import argparse
import csv
import json
import math
from pathlib import Path

from combireg import core as C

PHASE_LABEL = {"All": "All", "G1": "G1", "S": "S", "SG2": "S/G2", "G2M": "G2/M", "MG1": "M/G1"}
G1_SETTINGS = {"p_threshold": 2e-15, "min_promoters": 60, "tf_threshold": 1e-7}
OTHER_SETTINGS = {"p_threshold": 2e-5, "min_promoters": 8, "tf_threshold": 1e-2}
# Results/manual.htm of the website: the TFs it names for the G1 promoters with CGCGTC
MTH1_G1_TFS = ["MBP1", "SWI6", "SWI4", "STB1", "STE12", "ASH1", "DIG1"]


def exponent(log10p):
    return int(math.floor(log10p))


def names(tfs):
    return ", ".join(sorted(t.capitalize() for t in tfs)) or "none"


def sci(text):
    """'5 x 10-7' or '2*10-13' as '5e-7'."""
    t = text.replace("×", "x").replace("*", "x").replace(" ", "")
    mant, _, exp = t.partition("x10")
    return f"{mant}e{exp}" if exp else f"1e{t[2:]}"


def scaled(printed, value):
    """A printed p-value such as '5e-7' and ours, both in units of the printed power of ten: the checker's
    absolute floor of 1e-12 would otherwise pass any two tiny numbers. Returns (unit text, expected, observed)."""
    mant, exp = printed.lower().split("e")
    return f"in units of 10^{int(exp)}", mant, float(f"{value / 10 ** int(exp):.4g}")


def pfield(name, printed, value, **more):
    unit, mant, obs = scaled(printed, value)
    return dict({"name": f"{name}, {unit}", "expected": mant, "observed": obs}, **more)


def single_fields(rows, cells):
    """Fields for a table of over-represented motifs: is each printed motif in our list, and its exponent."""
    by = {(c["tf"], c["phase"], c["motif"]): c for c in cells}
    listed, expo = [], []
    for r in rows:
        for motif, e in r["motifs"]:
            c = by[(r["tf"], r["phase"], motif)]
            name = f"{r['tf'].capitalize()}, {PHASE_LABEL[r['phase']]}: {motif}"
            listed.append({"name": name, "expected": "listed", "observed": "listed" if c["in_our_list"] else "not listed"})
            expo.append({"name": name, "expected": str(int(e)), "observed": exponent(c["log10p"]),
                         "log10p": round(c["log10p"], 3), "a": c["a"], "c": c["c"]})
    return listed, expo


def exponent_summary(cells, one_sided=False):
    shift = math.log10(2) if one_sided else 0.0
    d = [exponent(c["log10p"] - shift) - int(c["published_exponent"]) for c in cells]
    return {"cells": len(d), "listed": sum(c["in_our_list"] for c in cells), "exact": sum(x == 0 for x in d),
            "within_one": sum(abs(x) <= 1 for x in d), "mean_difference": round(sum(d) / len(d), 3),
            "ours_weaker": sum(x > 0 for x in d), "ours_stronger": sum(x < 0 for x in d)}


def summary(fields):
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from check_results import field_matches
    hit = sum(field_matches(f, f.get("tolerance") or {"printed": True}) for f in fields)
    return {"fields": len(fields), "as_printed": hit}


def table2_rows(pub, an):
    """One record for each row of Table 2: the variant the printed exponent belongs to, and our numbers."""
    sheet = {}
    for r in pub["spreadsheet"]:
        sheet.setdefault((r["phase"], tuple(sorted(C.canonical(m) for m in r["motifs"]))), r)
    rows = []
    for i, r in enumerate(pub["table2"]):
        ours = [x for x in an["table2"] if x["row"] == i]
        chosen, how = ours[0], "the only motif set of the row"
        site = []
        for x in ours:
            s = sheet.get((r["phase"], tuple(sorted(x["motifs"]))))
            two = 2 * s["p_one_sided"] if s and s["p_one_sided"] > 0 else None
            site.append(two)
        if len(ours) > 1:
            match = [x for x, two in zip(ours, site) if two and exponent(math.log10(two)) == int(r["exponent"])]
            if match:
                chosen, how = match[0], "the motif set whose p-value in the website's spreadsheet has the printed exponent"
            else:
                how = "the first motif set of the row (the spreadsheet does not single one out)"
        rows.append({"row": i, "phase": r["phase"], "label": r["label"], "published": r, "chosen": chosen, "how": how,
                     "variants": ours, "site_two_sided": site,
                     "site_p_of_chosen": site[ours.index(chosen)]})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("published")
    ap.add_argument("analysis")
    ap.add_argument("variants")
    ap.add_argument("out")
    ap.add_argument("--csv")
    a = ap.parse_args()
    pub = json.load(open(Path(a.published) / "published_values.json"))
    an = json.load(open(a.analysis))
    variants = {p.stem.replace("analysis_", ""): json.load(open(p)) for p in sorted(Path(a.variants).glob("analysis_*.json"))}
    items, facts, hyp = {}, {}, {}
    S, T = an["single"], an["text"]
    cells = S["published_cells"]

    # ---- Table 1 and Web Table A
    for key, rows in (("table1", pub["table1"]), ("web.tableA", pub["web_table_a"])):
        listed, expo = single_fields(rows, cells)
        if key == "web.tableA":
            ours = {(r["tf"], r["phase"]): len(r["motifs"]) for r in S["pairs"]}
            listed.append({"name": "TF and gene-set pairs with at least one motif", "expected": str(len(rows)), "observed": len(ours)})
            for r in rows:
                listed.append({"name": f"{r['tf'].capitalize()}, {PHASE_LABEL[r['phase']]}: number of motifs listed",
                               "expected": str(len(r["motifs"])), "observed": ours.get((r["tf"], r["phase"]), 0)})
            extra = [k for k in ours if k not in {(r["tf"], r["phase"]) for r in rows}]
            facts["pairs_ours_not_published"] = len(extra)
        items[f"{key}.motifs"] = {"fields": listed, "summary": summary(listed)}
        items[f"{key}.exponents"] = {"fields": expo, "summary": summary(expo)}

    # ---- Table 2
    rows2 = table2_rows(pub, an)
    targets = {(t["phase"], tuple(sorted(C.canonical(m) for m in t["motifs"]))): t for t in an["targets"]}
    f_exp, f_found, f_tfs, f_chip = [], [], [], []
    for r in rows2:
        c, p = r["chosen"], r["published"]
        name = f"{PHASE_LABEL[r['phase']]}: {r['label']}"
        f_exp.append({"name": name, "expected": str(int(p["exponent"])), "observed": exponent(c["log10p"]),
                      "log10p": round(c["log10p"], 3), "a": c["a"], "c": c["c"], "motifs": c["motifs"]})
        found = [x for x in r["variants"] if x["found"]]
        f_found.append({"name": name, "expected": "found", "observed": "found" if found else "not found",
                        "passes_thresholds": any(x["passes_thresholds"] for x in r["variants"]),
                        "coherent": any(x["coherent"] for x in r["variants"]),
                        "before_merging": any(x["found_before_merging"] for x in r["variants"])})
        f_tfs.append({"name": name, "expected": names(p["over_tfs"]), "observed": names(c["over_tfs"])})
        for motif, tfs in p["components"].items():
            ours = set()
            for x in r["variants"]:
                ours |= set(x["chip_tfs"].get(C.canonical(motif), []))
            f_chip.append({"name": f"{name}: {motif}", "expected": names(tfs), "observed": names(ours)})
    items["table2.exponents"] = {"fields": f_exp, "summary": summary(f_exp)}
    items["table2.found"] = {"fields": f_found, "summary": summary(f_found)}
    items["table2.tfs"] = {"fields": f_tfs, "summary": summary(f_tfs)}
    items["table2.chip_tfs"] = {"fields": f_chip, "summary": summary(f_chip)}

    # ---- the website's spreadsheet of combinations
    f_asd, f_p = [], []
    for s, o in zip(pub["spreadsheet"], an["spreadsheet"]):
        name = f"row {o['row'] + 1}, {PHASE_LABEL[s['phase']]}: {' and '.join(s['motifs'])}"
        if s.get("asd") is not None and o.get("asd") is not None:
            f_asd.append({"name": name, "expected": repr(s["asd"]), "observed": o["asd"], "tolerance": {"abs": 1e-12}})
        if s["p_one_sided"] > 0:
            f_p.append(pfield(name, f"{s['p_one_sided']:.3e}", o["p"] / 2, a=o["a"], c=o["c"], p_published=s["p_one_sided"], p_ours=o["p"] / 2))
    f_st = [{"name": f"row {o['row'] + 1}, {PHASE_LABEL[s['phase']]}: {' and '.join(s['motifs'])}",
             "expected": names(s["over_tfs"]), "observed": names(o["over_tfs"])} for s, o in zip(pub["spreadsheet"], an["spreadsheet"])]
    items["web.spreadsheet.tfs"] = {"fields": f_st, "summary": summary(f_st)}
    items["web.spreadsheet.asd"] = {"fields": f_asd, "summary": summary(f_asd)}
    items["web.spreadsheet.p"] = {"fields": f_p, "summary": summary(f_p)}
    facts["sheet_rows"] = len(pub["spreadsheet"])
    facts["sheet_p_zero"] = sum(s["p_one_sided"] == 0 for s in pub["spreadsheet"])
    dl = [abs(math.log10(f["p_ours"]) - math.log10(f["p_published"])) for f in f_p]
    facts["sheet_p_same_exponent"] = sum(exponent(math.log10(f["p_ours"])) == exponent(math.log10(f["p_published"])) for f in f_p)
    facts["sheet_p_within_12pct"] = sum(x < 0.05 for x in dl)
    facts["sheet_found"] = sum(o["found"] for o in an["spreadsheet"])
    facts["sheet_pass"] = sum(o["passes_thresholds"] for o in an["spreadsheet"])

    # the spreadsheet's p-values with one more background gene (697) and our promoter counts
    n697 = []
    for s, o in zip(pub["spreadsheet"], an["spreadsheet"]):
        if s["p_one_sided"] > 0:
            r = C.combination_test(o["a"], o["a"] + o["b"], o["c"], o["c"] + o["d"] + 1)
            n697.append(pfield("p", f"{s['p_one_sided']:.3e}", 10 ** r["log10p"] / 2))
    hyp["spreadsheet_p_with_697_background_genes"] = {"rows": len(n697), "as_printed": summary(n697)["as_printed"],
                                                      "as_printed_with_ours": summary(f_p)["as_printed"]}

    # the G1 lists of over-represented TFs with a threshold of 1e-8 in place of the stated 1e-7
    g1 = [(s, o) for s, o in zip(pub["spreadsheet"], an["spreadsheet"]) if s["phase"] == "G1"]
    hyp["g1_tf_threshold"] = {"rows": len(g1),
                              "same_set_at_1e-7": sum(names(s["over_tfs"]) == names(o["over_tfs"]) for s, o in g1),
                              "same_set_at_1e-8": sum(names(s["over_tfs"]) == names(t["tf"] for t in o["tfs"] if t["p"] < 1e-8) for s, o in g1)}

    # ---- the archived target-gene lists
    f_t, f_tt = [], []
    by_row = {}
    for r in rows2:
        for x in r["variants"]:
            by_row[(r["phase"], tuple(sorted(x["motifs"])))] = r
    for t in an["targets"]:
        name = f"{PHASE_LABEL[t['phase']]}: {' and '.join(t['motifs'])}"
        f_t.append({"name": f"{name}, genes with the combination", "expected": str(t["published_in_phase_set"]), "observed": t["ours"]})
        f_t.append({"name": f"{name}, published genes also in ours", "expected": str(t["published_in_phase_set"]), "observed": t["both"]})
        r = by_row.get((t["phase"], tuple(sorted(C.canonical(m) for m in t["motifs"]))))
        if r:
            st = G1_SETTINGS if t["phase"] == "G1" else OTHER_SETTINGS
            ours = [x["tf"] for x in t["tfs_from_published_list"] if x["p"] < st["tf_threshold"]]
            f_tt.append({"name": f"{PHASE_LABEL[r['phase']]}: {r['label']}", "expected": names(r["published"]["over_tfs"]), "observed": names(ours)})
    items["web.targets"] = {"fields": f_t, "summary": summary(f_t)}
    items["web.targets.tfs"] = {"fields": f_tt, "summary": summary(f_tt)}
    facts["targets_published"] = sum(t["published_in_phase_set"] for t in an["targets"])
    facts["targets_both"] = sum(t["both"] for t in an["targets"])
    facts["targets_ours"] = sum(t["ours"] for t in an["targets"])
    facts["targets_outside"] = sum(t["published_outside_phase_set"] for t in an["targets"])

    # ---- statements of the text
    tx = pub["text"]
    I = an["inputs"]
    items["text.inputs"] = {"fields": [
        {"name": "Regulators with ChIP data", "expected": tx["regulators"], "observed": I["regulators"]},
        {"name": "Promoters with ChIP data, used as the whole set", "expected": tx["promoters"], "observed": I["promoters"]}]}
    items["text.tfs_with_motifs"] = {"fields": [
        {"name": "Regulators with at least one over-represented motif", "expected": tx["tfs_with_motifs"], "observed": len(S["tfs_with_motifs"])}]}
    g2m = next(t for t in an["targets"] if t["phase"] == "G2M")
    pl = {x["tf"]: x["p"] for x in g2m["tfs_from_published_list"]}
    items["text.fkh"] = {"fields": [
        pfield("Fkh2, p-value over the G2/M promoters with GTAAACA and TTCCTAA", sci(tx["fkh2_p"]), T["fkh"]["FKH2"]),
        pfield("Fkh1, the same", sci(tx["fkh1_p"]), T["fkh"]["FKH1"]),
        {"name": "Fkh2 is the more significant of the two", "expected": "yes", "observed": "yes" if T["fkh"]["FKH2"] < T["fkh"]["FKH1"] else "no"}]}
    fkh_pub = [
        pfield("Fkh2, p-value over the website's list of G2/M promoters with GTAAACA and TTAGGAA", sci(tx["fkh2_p"]), pl["FKH2"]),
        pfield("Fkh1, the same", sci(tx["fkh1_p"]), pl["FKH1"])]
    items["web.targets.fkh"] = {"fields": fkh_pub}
    facts.update({"fkh_promoters": T["fkh"]["promoters"], "fkh_promoters_published": g2m["published_in_phase_set"],
                  "fkh2_ours": f"{T['fkh']['FKH2']:.1e}", "fkh1_ours": f"{T['fkh']['FKH1']:.1e}",
                  "fkh2_list": f"{pl['FKH2']:.1e}", "fkh1_list": f"{pl['FKH1']:.1e}"})

    sp, spp = T["s_phase"], T["s_phase_published_list"]

    def s_fields(block, all_asd, where):
        other = block["other"]["tfs"]
        f = [{"name": f"{where}: {tf.capitalize()} over-represented at p < 10^-3 among the non-histone genes",
              "expected": exp, "observed": "yes" if other.get(tf, 1) < 1e-3 else "no"}
             for tf, exp in (("SWI4", "yes"), ("MBP1", "yes"), ("FKH2", "yes"), ("HIR1", "no"))]
        if all_asd is not None:
            f.append({"name": f"{where}: the score of the histone genes is lower than that of all the genes", "expected": "yes",
                      "observed": "yes" if block["histone"]["asd"] < all_asd else "no"})
            f.append({"name": f"{where}: the score of the other genes is lower than that of all the genes", "expected": "yes",
                      "observed": "yes" if block["other"]["asd"] < all_asd else "no"})
        return f
    items["text.s_phase"] = {"fields": s_fields(sp, sp["all"]["asd"], "Our genes")}
    items["web.targets.s_phase"] = {"fields": s_fields(spp, None, "The website's list")}
    facts.update({"s_genes": len(sp["all"]["genes"]), "s_hist": len(sp["histone"]["genes"]), "s_other": len(sp["other"]["genes"]),
                  "s_asd_all": f"{sp['all']['asd']:.3f}", "s_asd_hist": f"{sp['histone']['asd']:.3f}", "s_asd_other": f"{sp['other']['asd']:.3f}",
                  "s_other_tfs": ", ".join(f"{k.capitalize()} {v:.5f}" for k, v in sp["other"]["tfs"].items() if k in ("SWI4", "MBP1", "FKH2")),
                  "s_pub_hist": len(spp["histone"]["genes"]), "s_pub_other": len(spp["other"]["genes"]),
                  "s_pub_other_tfs": ", ".join(f"{k.capitalize()} {v:.5f}" for k, v in spp["other"]["tfs"].items() if v < 1e-3)})

    hp = T["histone_promoters"]["tfs"]
    items["text.histone"] = {"fields": [
        {"name": f"{tf.capitalize()} over-represented for the histone promoters", "expected": "yes", "observed": "yes" if tf in hp else "no"}
        for tf in ("MET4", "SWI4", "HIR1", "HIR2")]}
    facts.update({"histone_n": len(T["histone_promoters"]["genes"]),
                  "histone_tfs": ", ".join(f"{k.capitalize()} {v:.1e}" for k, v in hp.items())})

    words = {"nine": "9"}
    items["text.cgcgtc_tfs"] = {"fields": [
        {"name": "TFs with CGCGTC among their over-represented motifs", "expected": words[tx["cgcgtc_tfs"]], "observed": len(T["cgcgtc_tfs"])},
        {"name": "Swi4, Swi6 and Mbp1 (SBF and MBF) are among them", "expected": "yes",
         "observed": "yes" if {"SWI4", "SWI6", "MBP1"} <= set(T["cgcgtc_tfs"]) else "no"}]}
    pub_c = sorted({r["tf"] for r in pub["web_table_a"] for m, _ in r["motifs"] if C.canonical(m) == C.canonical("CGCGTC")})
    facts.update({"cgcgtc_ours": names(T["cgcgtc_tfs"]), "cgcgtc_site": names(pub_c), "cgcgtc_site_n": len(pub_c),
                  "cgcgtc_missing": names(set(pub_c) - set(T["cgcgtc_tfs"]))})

    w, m = pub["website_text"], T["mth1"]
    g1 = T["cgcgtc_g1"]["tfs"]
    items["web.mth1"] = {"fields": [
        pfield("Mth1 targets, CAGCAG: p-value", sci(w["mth1_cagcag_p"]), m["CAGCAG"]["p"]),
        pfield("Mth1 targets, CGCGTC: p-value", sci(w["mth1_cgcgtc_p"]), m["CGCGTC"]["p"]),
        pfield("G1, CAGCAG and CGCGTC: p-value", sci(w["mth1_g1_combination_p"]), 10 ** m["G1_CAGCAG_CGCGTC"]["log10p"]),
        {"name": "The TFs over-represented in the G1 promoters with CGCGTC", "expected": names(MTH1_G1_TFS), "observed": names(g1)},
        {"name": "CAGCAG is in our list for Mth1", "expected": "listed",
         "observed": "listed" if any(tf == "MTH1" for tf, _ in S["pool"].get(C.canonical("CAGCAG"), [])) else "not listed"}]}
    facts.update({"mth1_fg": m["foreground"], "mth1_cgcgtc_a": m["CGCGTC"]["a"], "mth1_combo_a": m["G1_CAGCAG_CGCGTC"]["a"],
                  "cgcgtc_g1_promoters": T["cgcgtc_g1"]["promoters"], "cgcgtc_g1_tfs": names(g1)})

    # ---- the regulators and pairs with motifs against the website's, and step 1 without one promoter
    site_regs = {r["tf"] for r in pub["web_table_a"]}
    site_pairs = {(r["tf"], r["phase"]) for r in pub["web_table_a"]}
    our_regs, our_pairs = set(S["tfs_with_motifs"]), {(r["tf"], r["phase"]) for r in S["pairs"]}
    facts.update({"regs_site_n": len(site_regs), "regs_site_in_ours": len(site_regs & our_regs),
                  "regs_extra_n": len(our_regs - site_regs), "regs_extra": names(our_regs - site_regs),
                  "regs_missing_n": len(site_regs - our_regs),
                  "pairs_site_n": len(site_pairs), "pairs_site_in_ours": len(site_pairs & our_pairs),
                  "pairs_extra": "; ".join(f"{tf.capitalize()} {PHASE_LABEL[ph]}" for tf, ph in sorted(our_pairs - site_pairs)) or "none"})
    w1 = S.get("without_one_promoter")
    if w1:
        left = set(w1["tfs_with_motifs"])
        lost_words = w1["words_of_the_lost"]
        hyp["without_one_promoter"] = {
            "gene": w1["gene"], "regulators": len(left), "pairs": w1["pairs"],
            "regulators_on_website": len(left & site_regs), "regulators_not_on_website": len(left - site_regs),
            "lost": names(w1["tfs_lost"]), "lost_n": len(w1["tfs_lost"]), "gained_n": len(w1["tfs_gained"]),
            "words": len(lost_words), "words_mostly_in_the_promoter": sum(2 * x["in_the_promoter"] > x["a"] for x in lost_words),
            "least_share": "{in_the_promoter} of {a}".format(**min(lost_words, key=lambda x: x["in_the_promoter"] / x["a"])) if lost_words else "",
            "detail": "; ".join(f"{x['tf'].capitalize()} {x['motif']} {x['in_the_promoter']} of {x['a']}" for x in lost_words)}

    # ---- hypotheses: one setting changed at a time
    main_s = exponent_summary(cells)
    hyp["main"] = {"web_table_a": main_s, "pairs": len(S["pairs"]), "regulators": len(S["tfs_with_motifs"]),
                   "table2_exponents": items["table2.exponents"]["summary"]["as_printed"]}
    hyp["one_sided"] = {"web_table_a": exponent_summary(cells, one_sided=True)}
    for name, v in variants.items():
        r2 = table2_rows(pub, v)
        hyp[name] = {"web_table_a": exponent_summary(v["single"]["published_cells"]), "pairs": len(v["single"]["pairs"]),
                     "regulators": len(v["single"]["tfs_with_motifs"]),
                     "table2_exponents": sum(exponent(r["chosen"]["log10p"]) == int(r["published"]["exponent"]) for r in r2),
                     "targets_both": sum(t["both"] for t in v["targets"]), "targets_ours": sum(t["ours"] for t in v["targets"]),
                     "constant_background": v["inputs"]["constant_background"],
                     "regulators_on_website": len(set(v["single"]["tfs_with_motifs"]) & site_regs)}
    hyp["main"].update({"targets_both": facts["targets_both"], "targets_ours": facts["targets_ours"],
                        "constant_background": I["constant_background"],
                        "regulators_on_website": len(our_regs & site_regs)})
    # Table 2 with the website's promoter counts in place of ours (our background count)
    n_fg = I["gene_sets"]
    swap = []
    for r in rows2:
        c = r["chosen"]
        t = targets.get((r["phase"], tuple(sorted(c["motifs"]))))
        if t is None:
            for x in r["variants"]:
                t = t or targets.get((r["phase"], tuple(sorted(x["motifs"]))))
        if t is None:
            continue
        res = C.combination_test(t["published_in_phase_set"], n_fg[r["phase"]], c["c"], I["constant_background"])
        swap.append({"row": r["label"], "published": int(r["published"]["exponent"]), "a_published": t["published_in_phase_set"],
                     "a_ours": c["a"], "c_ours": c["c"], "ours": exponent(c["log10p"]), "with_published_a": exponent(res["log10p"])})
    hyp["table2_with_published_promoter_counts"] = {"rows": swap, "as_printed": sum(s["with_published_a"] == s["published"] for s in swap),
                                                    "as_printed_ours": sum(s["ours"] == s["published"] for s in swap)}
    site = [(r, r["site_p_of_chosen"]) for r in rows2 if r["site_p_of_chosen"]]
    hyp["table2_is_twice_the_spreadsheet"] = {"rows": len(site),
                                              "same_exponent": sum(exponent(math.log10(p)) == int(r["published"]["exponent"]) for r, p in site),
                                              "one_sided_same_exponent": sum(exponent(math.log10(p / 2)) == int(r["published"]["exponent"]) for r, p in site)}

    # ---- the paper against itself and its website
    wa = {(r["tf"], r["phase"], m): e for r in pub["web_table_a"] for m, e in r["motifs"]}
    t1 = [(r["tf"], r["phase"], m, e) for r in pub["table1"] for m, e in r["motifs"]]
    t1_same = sum(wa.get((tf, ph, m)) == e for tf, ph, m, e in t1)
    two = hyp["table2_is_twice_the_spreadsheet"]
    n_wa = len({r["tf"] for r in pub["web_table_a"]})
    implied = float(tx["horak_targets"]) * float(tx["pramila_targets"]) / float(tx["yox1_expected_overlap"])
    checks = [
        (f"{t1_same} of {len(t1)} motifs of Table 1 are in Web Table A with the same exponent", t1_same == len(t1)),
        (f"Web Table A lists {n_wa} regulators, the text says {tx['tfs_with_motifs']}", str(n_wa) == tx["tfs_with_motifs"]),
        (f"Web Table A lists CGCGTC for {len(pub_c)} regulators, the text says {tx['cgcgtc_tfs']}", str(len(pub_c)) == words[tx["cgcgtc_tfs"]]),
        (f"{two['same_exponent']} of {two['rows']} exponents of Table 2 that the spreadsheet also gives are the exponent of twice its p-value",
         two["same_exponent"] == two["rows"]),
        (f"the expected overlap of {tx['yox1_expected_overlap']} genes between {tx['horak_targets']} and {tx['pramila_targets']} targets implies "
         f"{implied:,.0f} genes in all, about the size of the yeast genome", 5500 < implied < 6600)]
    arithmetic = {"passed": all(ok for _, ok in checks), "detail": "; ".join(t for t, _ in checks) + ".",
                  "checks": [{"statement": t, "holds": bool(ok)} for t, ok in checks]}

    # ---- more facts: the regulators that differ per component motif, the extras, the genes that differ
    ours_p = {(r["tf"], r["phase"], C.canonical(m["motif"])): m["log10p"] for r in S["pairs"] for m in r["motifs"]}
    diffs = []
    for r in rows2:
        for motif, tfs in r["published"]["components"].items():
            mine = set()
            for x in r["variants"]:
                mine |= set(x["chip_tfs"].get(C.canonical(motif), []))
            for tf in sorted(mine - set(tfs)):
                best = min((v, ph) for (t, ph, m), v in ours_p.items() if t == tf and m == C.canonical(motif))
                diffs.append(f"{tf.capitalize()} for {motif} ({PHASE_LABEL[r['phase']]} row; ours 10^{best[0]:.1f} in {PHASE_LABEL[best[1]]})")
            for tf in sorted(set(tfs) - mine):
                diffs.append(f"no {tf.capitalize()} for {motif} ({PHASE_LABEL[r['phase']]} row)")
    facts["chip_diffs"] = "; ".join(dict.fromkeys(diffs))
    facts["wa_extra_p"] = "; ".join(f"{c['tf'].capitalize()} {PHASE_LABEL[c['phase']]} {c['motif']} (10^{c['log10p']:.1f})" for c in S["not_published"])
    facts["wa_extra_near"] = sum(c["log10p"] > -9 for c in S["not_published"])
    facts["wa_extra_far"] = sum(c["log10p"] <= -9 for c in S["not_published"])
    facts["targets_same_lists"] = sum(not t["published_only"] and not t["ours_only"] for t in an["targets"])
    facts["targets_lists"] = len(an["targets"])
    facts["targets_missing"] = ", ".join(sorted({g for t in an["targets"] for g in t["published_only"]}))
    facts["targets_missing_n"] = facts["targets_published"] - facts["targets_both"]
    facts["targets_extra_n"] = facts["targets_ours"] - facts["targets_both"]
    facts["fkh_missing"] = ", ".join(g2m["published_only"]) or "none"
    same = [t for t in an["targets"] if not t["published_only"] and not t["ours_only"]]
    sheet = {(s_["phase"], tuple(sorted(C.canonical(m) for m in s_["motifs"]))): (s_, o) for s_, o in zip(pub["spreadsheet"], an["spreadsheet"])}
    with_list = [(t, sheet[(t["phase"], tuple(sorted(C.canonical(m) for m in t["motifs"])))]) for t in an["targets"]
                 if (t["phase"], tuple(sorted(C.canonical(m) for m in t["motifs"]))) in sheet]
    facts["asd_lists"] = len(with_list)
    facts["asd_lists_same"] = sum(not t["published_only"] and not t["ours_only"] for t, _ in with_list)
    facts["asd_lists_same_match"] = sum(not t["published_only"] and not t["ours_only"] and abs(so[0]["asd"] - so[1]["asd"]) < 1e-12 for t, so in with_list)
    facts["asd_lists_diff_match"] = sum(bool(t["published_only"] or t["ours_only"]) and abs(so[0]["asd"] - so[1]["asd"]) < 1e-12 for t, so in with_list)
    sc = T["s_phase_cgcgaa"]
    facts.update({"s12_genes": len(sc["all"]["genes"]), "s12_other": len(sc["other"]["genes"]),
                  "s12_other_tfs": ", ".join(f"{k.capitalize()} {v:.4f}" for k, v in sc["other"]["tfs"].items())})
    # numbers the prose of the notes cites
    def ten(p, digits=1):
        e = int(math.floor(math.log10(p)))
        return f"{p / 10 ** e:.{digits}f} x 10^{e}"
    missing = [c for c in cells if not c["in_our_list"]]
    short = [c for c in missing if c["log10p"] > -8]
    past = []
    for c in missing:
        if c["log10p"] <= -8:
            mine = [m["log10p"] for r in S["pairs"] if (r["tf"], r["phase"]) == (c["tf"], c["phase"]) for m in r["motifs"]]
            why = (f"the {len(mine)} words ours lists for the pair are all stronger, the weakest 10^{max(mine):.1f}"
                   if mine and max(mine) < c["log10p"] else "past the threshold, and dropped by the ten-best rule or the merging")
            past.append(f"{c['tf'].capitalize()} {PHASE_LABEL[c['phase']]} {c['motif']} ({c['published_exponent']}, ours 10^{c['log10p']:.1f}; {why})")
    facts.update({"wa_not_listed_n": len(missing), "wa_not_listed_short_n": len(short), "wa_not_listed_past_n": len(past),
                  "wa_not_listed_short": "; ".join(f"{c['tf'].capitalize()} {PHASE_LABEL[c['phase']]} {c['motif']} ({c['published_exponent']}, ours 10^{c['log10p']:.2f})" for c in short),
                  "wa_not_listed_past": "; ".join(past) or "none",
                  "t1_not_listed": "; ".join(f["name"] for f in items["table1.motifs"]["fields"] if f["observed"] != "listed") or "none",
                  "t1_not_listed_n": sum(f["observed"] != "listed" for f in items["table1.motifs"]["fields"])})
    fc = next(c for c in cells if (c["tf"], c["phase"], c["motif"]) == ("FKH2", "All", "CGCGTC"))
    facts["fkh2_cgcgtc"] = f"10^{fc['log10p']:.1f}"
    g1row = next(r for r in rows2 if r["phase"] == "G1" and sorted(r["chosen"]["motifs"]) == ["ACGCGA", "CGCGAA"])
    facts["g1_swi6_p"] = ten(next(t["p"] for t in g1row["chosen"]["tfs"] if t["tf"] == "SWI6"))
    facts["mth1_ps"] = ", ".join(f"{f['observed']:.1f} x 10^{f['name'].rsplit('10^', 1)[1]}" for f in items["web.mth1"]["fields"][:3])
    facts["mth1_ps_site"] = ", ".join(f"{f['expected']} x 10^{f['name'].rsplit('10^', 1)[1]}" for f in items["web.mth1"]["fields"][:3])
    facts["t2_tfs_extra"] = "; ".join(f"{', '.join(sorted(set(f['observed'].split(', ')) - set(f['expected'].split(', '))))} in {f['name']}"
                                      for f in f_tfs if f["observed"] != f["expected"])
    facts["t2_tfs_all_printed_in_ours"] = sum(set(f["expected"].split(", ")) <= set(f["observed"].split(", ")) for f in f_tfs)
    facts["t2_rows_found_only_given"] = sum(not x["all_in_pool"] for r in rows2 for x in [r["chosen"]])
    facts["t2_max_gap_row"] = max(f_exp, key=lambda f: abs(f["observed"] - int(f["expected"])))["name"]
    extra_pairs = our_pairs - site_pairs
    facts["wa_extra_other_n"] = sum((c["tf"], c["phase"]) not in extra_pairs for c in S["not_published"])
    facts["wa_extra_pairs_n"] = sum((c["tf"], c["phase"]) in extra_pairs for c in S["not_published"])
    sd = []
    for s_, o in zip(pub["spreadsheet"], an["spreadsheet"]):
        for tf in sorted(set(s_["over_tfs"]) ^ set(o["over_tfs"])):
            pt = next((t["p"] for t in o["tfs"] if t["tf"] == tf), None)
            sd.append(f"row {o['row'] + 1} ({PHASE_LABEL[s_['phase']]}), {tf.capitalize()} "
                      f"{'in ours only' if tf in o['over_tfs'] else 'on the website only'}, our p = {ten(pt) if pt is not None else 'above 0.01'}")
    facts["sheet_tf_diffs"] = "; ".join(sd)
    wd = [abs(exponent(c["log10p"]) - int(c["published_exponent"])) for c in cells]
    facts.update({"wa_within_two": sum(x <= 2 for x in wd), "wa_off_three": sum(x >= 3 for x in wd), "wa_max_gap": max(wd)})
    t2d = [abs(f["observed"] - int(f["expected"])) for f in f_exp]
    facts.update({"t2_within_one": sum(x <= 1 for x in t2d), "t2_max_gap": max(t2d)})

    # ---- facts for the notes
    facts.update({
        "t1_cells": items["table1.exponents"]["summary"]["fields"], "t1_listed": items["table1.motifs"]["summary"]["as_printed"],
        "t1_exact": items["table1.exponents"]["summary"]["as_printed"],
        "wa_cells": main_s["cells"], "wa_listed": main_s["listed"], "wa_exact": main_s["exact"], "wa_within_one": main_s["within_one"],
        "wa_mean": f"{main_s['mean_difference']:+.2f}", "wa_weaker": main_s["ours_weaker"], "wa_stronger": main_s["ours_stronger"],
        "wa_not_listed": "; ".join(f"{c['tf'].capitalize()} {PHASE_LABEL[c['phase']]} {c['motif']} ({c['published_exponent']}, ours 10^{c['log10p']:.1f})"
                                   for c in cells if not c["in_our_list"]),
        "wa_extra_n": len(S["not_published"]),
        "wa_extra": "; ".join(f"{c['tf'].capitalize()} {PHASE_LABEL[c['phase']]} {c['motif']}" for c in S["not_published"]),
        "pairs": len(S["pairs"]), "eligible_pairs": S["eligible_pairs"], "regulators_with": len(S["tfs_with_motifs"]), "pool": len(S["pool"]),
        "const_bg": I["constant_background"],
        "found_counts": ", ".join(f"{PHASE_LABEL[ph]} {v['coherent']}" for ph, v in an["combinations"].items()),
        "phase_asd": ", ".join(f"{PHASE_LABEL[ph]} {v:.3f}" for ph, v in an["phase_asd"].items()),
        "t2_exact": items["table2.exponents"]["summary"]["as_printed"], "t2_found": items["table2.found"]["summary"]["as_printed"],
        "t2_tfs": items["table2.tfs"]["summary"]["as_printed"], "t2_chip": items["table2.chip_tfs"]["summary"]["as_printed"],
        "t2_chip_n": len(f_chip),
        "t2_log": "; ".join(f"{f['name']} 10^{f['log10p']:.2f} (a = {f['a']}, c = {f['c']})" for f in f_exp),
        "asd_n": len(f_asd), "asd_hit": items["web.spreadsheet.asd"]["summary"]["as_printed"],
        "p_n": len(f_p), "p_hit": items["web.spreadsheet.p"]["summary"]["as_printed"],
        "upstream_empty": I["upstream"]["genes_without_sequence"], "upstream_full": I["upstream"]["full_length_600"],
        "upstream_mean": f"{I['upstream']['mean_length']:.0f}",
        "expr_probes": I["expression"]["probes"], "expr_of": I["expression"]["of_4339"],
    })
    for k, v in items.items():
        v.setdefault("summary", summary(v["fields"]))
    # Sensitivity runs, not results: our step 4 fed the website's own gene lists. They move toward the paper by
    # construction, so they set no verdict; the causes cite them as hypothesis tests.
    sensitivity = {"what": "Our step 4 (the hypergeometric test with our sets of bound promoters) on the gene lists the "
                           "website prints for the rows of Table 2, in place of our own genes with each combination.",
                   "table2_tfs": items.pop("web.targets.tfs"), "fkh": items.pop("web.targets.fkh"),
                   "s_phase": items.pop("web.targets.s_phase")}
    facts["sens_tfs_hit"] = sensitivity["table2_tfs"]["summary"]["as_printed"]
    facts["sens_fkh_hit"] = sensitivity["fkh"]["summary"]["as_printed"]
    facts["sens_s_hit"] = sensitivity["s_phase"]["summary"]["as_printed"]
    # keys without dots: tools/check_results.py addresses a value by a dotted path
    items = {k.replace(".", "_"): v for k, v in items.items()}
    out = {"items": items, "hypotheses": hyp, "sensitivity": sensitivity, "facts": facts, "arithmetic": arithmetic,
           "table2": [{"row": r["label"], "phase": r["phase"], "compared_motifs": r["chosen"]["motifs"], "how_chosen": r["how"],
                       "spreadsheet_two_sided_p": r["site_p_of_chosen"]} for r in rows2]}
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
    if a.csv:
        with open(a.csv, "w", newline="") as fh:
            w_ = csv.writer(fh)
            w_.writerow(["item", "field", "published", "ours"])
            for k, v in items.items():
                for f in v["fields"]:
                    w_.writerow([k, f["name"], f["expected"], f["observed"]])
    for k, v in items.items():
        print(f"{k}: {v['summary']['as_printed']} of {v['summary']['fields']} as printed")


if __name__ == "__main__":
    main()
