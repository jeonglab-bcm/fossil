#!/usr/bin/env python3
"""The arithmetic check: the paper's claims recomputed from its own tables and supplements, and the
counts of the evaluation sets in Additional file 1 against the text.

This says whether we compute each statistic the way the paper did; it says nothing about our run.

Usage: text_arithmetic.py PUBLISHED_TABLES_JSON SUPPLEMENT_DIR S3_TXT OUT_DIR [PUBLISHED_CURVES_JSON]
(with the published curves, the dominance of the gated curve over the local one in Figs 3 and 4)
Writes arithmetic.json (each check with the paper's value and the value recomputed from its
tables) and dataset.json (chain counts of Additional file 1).
"""
import json
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path


def main(tables, sup, s3, out, pub_curves=None):
    t = json.load(open(tables))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    checks = []

    def add(name, paper, recomputed, ok):
        checks.append({"claim": name, "paper": paper, "recomputed": recomputed, "agrees": bool(ok)})

    t1 = t["table1"]
    sites = sum(int(t1[k]["sites"]) for k in ("Zn1", "Zn2", "Zn3", "Zn4"))
    add("Table 1: sites of the four types add up to 'Any'", t1["Any"]["sites"], sites, sites == int(t1["Any"]["sites"]))
    # Chains with at least one site: inclusion-exclusion over the bottom half of Table 1.
    single = sum(int(t1[k]["chains"]) for k in ("Zn1", "Zn2", "Zn3", "Zn4"))
    mt = {k: int(v) for k, v in t1["multiple_types"].items()}
    ie = single - sum(v for k, v in mt.items() if k.count(",") == 1) + sum(v for k, v in mt.items() if k.count(",") == 2) - mt["{1,2,3,4}"]
    add("Table 1: chains of the four types, by inclusion-exclusion over the multiple-type counts, give 'Any'", t1["Any"]["chains"], ie, ie == int(t1["Any"]["chains"]))

    t2 = t["table2"]
    types = ("Zn4", "Zn3", "Zn2", "Zn1")
    ligands = {k: int(t1[k]["sites"]) * int(k[2]) for k in types}
    for k in types:
        add(f"Table 2: {k} total = {k[2]} ligands x {t1[k]['sites']} sites", t2["Total"][k], ligands[k], ligands[k] == int(t2["Total"][k]))
    bad_fa, bad_fs, n = [], [], 0
    for a in "CHDENQ":
        row = t2[a]
        s = sum(int(row[k][0]) for k in types)
        add(f"Table 2: row {a} adds up to 'All'", row["All"], s, s == int(row["All"]))
        for k in types:
            na = int(row[k][0])
            fa = round(100 * na / int(t2["Total"][k]), 1)
            fs = round(100 * na / int(row["All"]), 1)
            n += 1
            if abs(fa - float(row[k][1])) > 0.051:
                bad_fa.append(f"{a} {k}: {row[k][1]} vs {fa}")
            if abs(fs - float(row[k][2])) > 0.051:
                bad_fs.append(f"{a} {k}: {row[k][2]} vs {fs}")
    # One known slip: C in Zn4, 663 / 956 = 69.35%, printed 69.3 (every other cell rounds to nearest).
    slips = [b for b in bad_fa if b.startswith("C Zn4:")]
    add(f"Table 2: fa recomputed from Na ({n} cells)", "printed", bad_fa or "all equal", not [b for b in bad_fa if b not in slips])
    if slips:
        checks[-1]["paper_error"] = "rounding slip: 663 / 956 = 69.351%, printed 69.3"
    add(f"Table 2: fs recomputed from Na ({n} cells)", "printed", bad_fs or "all equal", not bad_fs)
    de3 = int(t2["D"]["Zn3"][0]) + int(t2["E"]["Zn3"][0])
    de = int(t2["D"]["All"]) + int(t2["E"]["All"])
    add("Text: 'half of [DE] residues binding zinc are contained in Zn3 sites'", "about half", f"{100 * de3 / de:.1f}%", 0.4 <= de3 / de <= 0.6)
    add("Text: 'cysteines are mainly involved in structural sites' (fs of C in Zn4)", "mainly", t2["C"]["Zn4"][2] + "%", float(t2["C"]["Zn4"][2]) > 50)

    h4, h3 = float(t2["H"]["Zn4"][2]), float(t2["H"]["Zn3"][2])
    add("Text: 'histidines participate to both Zn4 and Zn3 sites with similar frequency' (fs of H, within a factor 1.25)",
        "similar", f"{h4}% and {h3}%", max(h4, h3) / min(h4, h3) <= 1.25)
    ratios = {a: float(t2[a]["Zn3"][1]) / float(t2[a]["Zn4"][1]) for a in "DE"}
    add("Text: 'aspartic and glutamic acids are much more common in catalytic sites' (fa in Zn3 over fa in Zn4, above 2)",
        "much more common", ", ".join(f"{a} {r:.1f}x" for a, r in ratios.items()), all(r > 2 for r in ratios.values()))
    from analyze_sites import TABLE3
    sls = next(n for key, _, n, _ in TABLE3 if key == "SLS")
    add("Text: 'most structural sites consist of two semi-patterns' (SLS sites of Table 3 over the Zn4 sites of Table 1, above half)",
        "most", f"{sls} of {t1['Zn4']['sites']} ({100 * sls / int(t1['Zn4']['sites']):.0f}%)", sls > int(t1["Zn4"]["sites"]) / 2)
    # 'whose distance ranges between 8 and 29' needs the separations of single sites, which the paper
    # does not print; it is tested on our sites only (tables.json claims).
    sl_ls = sum(n for key, _, n, _ in TABLE3 if key in ("SL", "LS"))
    add("Text: 'catalytic sites typically contain a semi-pattern and a single residue (SL or LS Type)' (SL and LS sites of Table 3 over the Zn3 sites of Table 1, above half)",
        "typically", f"{sl_ls} of {t1['Zn3']['sites']} ({100 * sl_ls / int(t1['Zn3']['sites']):.0f}%)", sl_ls > int(t1["Zn3"]["sites"]) / 2)
    # 'Interface sites are observed as a single semi-pattern in each chain'. Table 1 names the interface
    # sites: '2 (interface - Zn2)', two coordinating residues in the chain. A Zn2 site is a single
    # semi-pattern in its chain when its two ligands are [CHDE] x(0-7) [CHDE], which is Fig. 2a's
    # covered Zn2 bar. The paper's own figure does not support the sentence: a paper_error, not a
    # formula of ours that fails.
    cov2, nc2 = (int(x) for x in t["fig2"]["sites"]["Zn2"])
    add("Text: 'interface sites are observed as a single semi-pattern in each chain' (Zn2 sites of Fig. 2a holding the semi-pattern [CHDE] x(0-7) [CHDE], above half)",
        "observed (all interface sites)", f"{cov2} of {cov2 + nc2} ({100 * cov2 / (cov2 + nc2):.0f}%)", cov2 > (cov2 + nc2) / 2)
    if not checks[-1]["agrees"]:
        checks[-1]["paper_error"] = (f"the paper's own Fig. 2a gives {cov2} of {cov2 + nc2} interface (Zn2) sites with the semi-pattern "
                                     f"({100 * cov2 / (cov2 + nc2):.0f}%): the sentence does not hold on the paper's data")

    # 'The gating network consistently outperforms the local predictor' (Figs 3 and 4), on the published
    # curves read from the PDF: interpolated precision at the 99 recall levels 0.01 to 0.99.
    if pub_curves:
        from evaluate import VALUE_TOL, dominance
        pub = json.load(open(pub_curves))
        dom = {k: dominance(pub[k]["series"]["Gated"]["points"], pub[k]["series"]["Local"]["points"])
               for k in ("fig3.a", "fig3.b", "fig3.c", "fig4.a", "fig4.b", "fig4.c")}
        below = ", ".join(f"{k.replace('.', '').replace('fig', 'Fig. ')} {d['gated_below_local']} (by up to {d['largest_shortfall']:.4f})"
                          for k, d in dom.items() if d["gated_below_local"])
        # The every-level reading, which c2 used before, fails on the published curves themselves (by less
        # than the extraction resolves), so the formula is the one below: nowhere more than VALUE_TOL lower.
        worst = max(d["largest_shortfall"] for d in dom.values())
        add(f"Figs 3 and 4: 'the gating network consistently outperforms the local predictor', read as nowhere more than {VALUE_TOL} "
            "(the resolution of the curves read from the PDF) below the local curve at the 99 recall levels 0.01 to 0.99 (published curves; "
            "the stricter every-level reading fails on them)",
            "consistently", f"largest shortfall {worst:.4f}; below at every level: {below or 'nowhere'}", worst <= VALUE_TOL)
        dominance_published = dom
    else:
        dominance_published = None

    # The significance statements, from the paper's own printed AUCs and their Wilcoxon-Mann-Whitney
    # standard errors. The paper names no test; two readings are checked: the +/-1 SE intervals do not
    # overlap, and a two-sided z test of the difference with the two SEs combined as independent
    # (sqrt(se1^2 + se2^2)) at the 0.05 level. (The printed SEs cannot give a paired test.)
    import math
    from statistics import NormalDist
    tx = t["text"]
    for proc, label, quote in (("loo", "LOO", "confirming that the gating network attains a significant improvement"),
                               ("cv", "CV", "the performance of the gating network is still significantly higher")):
        (pal, psl), (pag, psg) = tx[f"{proc}_auc"]["local"], tx[f"{proc}_auc"]["gated"]
        al, sl, ag, sg = float(pal), float(psl), float(pag), float(psg)
        d, z = ag - al, (ag - al) / math.hypot(sl, sg)
        pz = 2 * (1 - NormalDist().cdf(abs(z)))
        add(f"Text ({label}): '{quote}' (AUC {pag} +/- {psg} against {pal} +/- {psl}: difference above the sum of the SEs)",
            "significant", f"difference {d:.3f}, sum of SEs {sl + sg:.3f}", d > sl + sg)
        add(f"Text ({label}): '{quote}' (two-sided z test of the difference, SEs combined as independent, p < 0.05)",
            "significant", f"z = {z:.2f}, p = {pz:.3f}", pz < 0.05)
    for proc in ("loo", "cv"):
        for a, (auc, se) in tx["de_auc"][proc].items():
            z = (float(auc) - 0.5) / float(se)
            add(f"Text ({proc.upper()}): {a} AUC {auc} +/- {se} 'significantly better than random' (z against 0.5 above 1.96)",
                "significantly better than random", f"z = {z:.1f}", z > 1.96)
    share = int(tx["not_confirmed_no_reason"]) / int(tx["previously_predicted"])
    add("Text: 'About 100 chains ... corresponding to about 3% of the previously predicted human zinc-proteome' (100 / 3,207, 2.5% to 3.5%)",
        "about 3%", f"{100 * share:.1f}%", 0.025 <= share < 0.035)

    f2 = t["fig2"]
    for kind, col in (("sites", "sites"), ("chains", "chains")):
        for k, (cov, nc) in f2[kind].items():
            ref = t1["Any" if k == "Overall" else k][col]
            add(f"Fig. 2 {kind} {k}: covered + not covered = Table 1", ref, int(cov) + int(nc), int(cov) + int(nc) == int(ref))

    for kind in ("sites", "chains"):
        for k in ("Overall", "Zn4"):
            cov, nc = (int(x) for x in f2[kind][k])
            add(f"Fig. 2: most {'' if k == 'Overall' else k + ' '}{kind} contain the semi-pattern [CHDE] x(0-7) [CHDE] (covered share above half)",
                "most (Fig. 2)", f"{cov} of {cov + nc} ({100 * cov / (cov + nc):.0f}%)", cov > (cov + nc) / 2)

    flags = defaultdict(int)
    for line in open(s3, encoding="latin-1"):
        p = [x.strip() for x in line.split("|")]
        if len(p) == 3 and p[1] in ("X", "-") and p[2] in ("X", "-"):
            flags[(p[1], p[2])] += 1
    pred = flags[("X", "X")] + flags[("-", "X")]
    prev = flags[("X", "X")] + flags[("X", "-")]
    add("Text: the SPCH-SVM identified 2,833 human zinc-binding chains (Additional file 3)", "2833", pred, pred == 2833)
    add("Text: 965 of 3,207 previously found chains not confirmed (Additional file 3)", "965 of 3207", f"{flags[('X', '-')]} of {prev}", flags[("X", "-")] == 965 and prev == 3207)
    add("Text: about 600 proteins not detected in [9] are predicted (Additional file 3)", "about 600", flags[("-", "X")], abs(flags[("-", "X")] - 600) <= 50)

    # A check with a paper_error is one where the paper's own numbers contradict its text (or, for the
    # slip, its own rounding); it is listed with the evidence and does not count as a formula of ours that fails.
    passed = all(c["agrees"] or c.get("paper_error") for c in checks)
    exact = sum(c["agrees"] and not c.get("paper_error") for c in checks)
    slips = sum(bool(c.get("paper_error")) and c["agrees"] for c in checks)
    unsupported = [c for c in checks if c.get("paper_error") and not c["agrees"]]
    slip = (f", plus {slips} with a rounding slip of the paper's (Table 2 fa, C in Zn4: 663/956 = 69.35%, printed 69.3)"
            if slips else "")
    if unsupported:
        slip += (f"; {len(unsupported)} {'statement does' if len(unsupported) == 1 else 'statements do'} not hold on the paper's own figures: "
                 + "; ".join(c["paper_error"] for c in unsupported))
    json.dump({"passed": passed, "detail": f"{exact} of {len(checks)} claims come back exactly from the paper's own tables, figures and Additional file 3{slip}",
               "checks": checks, "dominance_published": dominance_published,
               "c10_interface_zn2_published": {"covered": cov2, "sites": cov2 + nc2}}, open(out / "arithmetic.json", "w"), indent=1)

    # Chain counts of Additional file 1.
    chains = defaultdict(lambda: defaultdict(set))
    for f in sorted(Path(sup).glob("C*_*")):
        part = "loo" if f.name.endswith("loo") else "cv"
        for line in open(f):
            cls, ch = line.split()[:2]
            chains[part][ch].add(cls)
    allc = {c for part in chains.values() for c in part}
    zinc = {c for part in chains.values() for c, cl in part.items() if "1" in cl}
    ds = {"zinc_chains": len(zinc), "negative_chains": len(allc - zinc),
          "loo_zinc_chains": sum(1 for cl in chains["loo"].values() if "1" in cl),
          "loo_negative_chains": sum(1 for cl in chains["loo"].values() if "1" not in cl),
          "cv_zinc_chains": sum(1 for cl in chains["cv"].values() if "1" in cl),
          "cv_negative_chains": sum(1 for cl in chains["cv"].values() if "1" not in cl)}
    json.dump(ds, open(out / "dataset.json", "w"), indent=1)
    print(json.dumps({"passed": passed, "failed": [c for c in checks if not c["agrees"]], "dataset": ds}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:6])
