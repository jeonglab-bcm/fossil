"""Merge the run's numbers with the hand-written notes into results.json.

usage: build_results.py NOTES ANALYSIS SIMULATION GALACTOSE PUBLISHED_VALUES COMPARISON PACKAGE_JSON OUT

The notes file holds what a person writes (labels, sources, assumptions, causes, the claims'
text and tests) and the skill block; every number, and every claim's result, comes from this run.
Verdicts are not set here: check_results.py --write computes them from the numbers.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from networks import box_of  # noqa: E402

PANEL = {"fig1.a": "fig1a", "fig1.c": "fig1c", "fig4.a": "fig4a", "fig4.b": "fig4b", "fig4.c": "fig4c",
         "fig6.a.g25": "fig6a25", "fig6.a.g15": "fig6a15", "fig6.a.g05": "fig6a05",
         "fig6.b.g25": "fig6b25", "fig6.b.g15": "fig6b15", "fig6.b.g05": "fig6b05"}
PICTURES = dict(PANEL, **{"fig1.b": "fig1b", "fig2": "fig2", "fig3.a": "fig3a", "fig3.b": "fig3b"})
METHODS = ("standard", "pairwise", "frequentist", "latent")
MEP4 = ["DXR", "MCT", "CMK", "MECPS"]
MVA7 = ["AACT2", "HMGS", "HMGR2", "MK", "MPDC1", "FPPS1", "FPPS2"]
TABLE2_NAMES = {"Plastoquinonebiosynthesis": "Plastoquinone", "Carotenoidbiosynthesis": "Carotenoid",
                "Calvincycle": "Calvin cycle", "Histidinemetabolism": "Histidine", "Onecarbonpool": "One carbon pool",
                "Tocopherolbiosynthesis": "Tocopherol", "PorphyrinChlorophyllmetabolism": "Porphyrin/chlorophyll",
                "Phytosterolbiosynthesis": "Phytosterol"}


def field(name, expected, observed, **kw):
    return {"name": name, "expected": expected, "observed": observed, **kw}


def yes(flag):
    return "yes" if flag else "no"


def pixel_block(c):
    controls = [{"name": k, "kind": v["kind"], "score": v["score"]} for k, v in c["controls"].items()]
    best = max(v["score"] for v in controls)
    return {"tolerance_px": c["tolerance_px"], "dpi": c["dpi"],
            "published_near_ours": c["published_near_ours"], "ours_near_published": c["ours_near_published"],
            # the pass mark: halfway between the best control and a perfect score, and at least 99%
            "threshold": round(max(0.99, (best + 1.0) / 2.0), 4),
            "controls": controls}


def auc_of(xy):
    xy = np.array(sorted(map(tuple, xy)))
    x = np.r_[0.0, np.clip(xy[:, 0], 0, 1), 1.0]
    y = np.r_[0.0, np.clip(xy[:, 1], 0, 1), 1.0]
    return float(np.trapezoid(y, x))


def main(notes, analysis, simulation, galactose, published, comparison, package, out):
    notes = json.load(open(notes))
    an, sim, gal = json.load(open(analysis)), json.load(open(simulation)), json.load(open(galactose))
    pub, cmp_ = json.load(open(published)), json.load(open(comparison))
    pkg = json.load(open(package)) if Path(package).exists() else None
    items = {i["id"]: dict(i) for i in notes["items"]}
    causes = notes.get("causes", {})

    def put(iid, **kw):
        items[iid].update(kw)

    names = an["genes"]
    net, st, lat, fr = an["network"], an["standard"], an["latent"], an["frequentist"]
    nets = cmp_["networks"]

    # --- pixel-scored panels ------------------------------------------------------------------------
    for iid, panel in PANEL.items():
        put(iid, pixels=pixel_block(cmp_["panels"][panel]))
    for iid, pic in PICTURES.items():
        put(iid, outputs=[f"figure-reproduction/output/figures/{pic}_ours.png",
                          f"figure-reproduction/output/figures/{pic}_overlay.png"],
            layout={"drawn_on_published": True})

    # --- Figure 1b: the histogram, as shares of the gene pairs ---------------------------------------
    bars = cmp_["bars"]["fig1b"]
    pc, oc = bars["published_counts"], bars["our_counts"]
    put("fig1.b", values={"fields": [
        field(f"share of pairs with probability in ({k / 10:.1f}, {(k + 1) / 10:.1f}]" if k else "share of pairs with probability in [0, 0.1]",
              f"{pc[k] / sum(pc):.2f}", round(oc[k] / sum(oc), 2)) for k in range(10)],
        "tolerance": {"printed": True}})

    # --- Figures 2 and 3: the drawn edges, box by box -------------------------------------------------
    def edge_fields(pub_edges, ours_edges):
        ours_edges = {tuple(e) for e in ours_edges}
        return [field(f"{a} - {b}", "edge", "edge" if (a, b) in ours_edges else "no edge")
                for a, b in sorted(map(tuple, pub_edges))]

    def boxes(gene_edges):
        return {tuple(sorted((box_of(a), box_of(b)))) for a, b in gene_edges if box_of(a) != box_of(b)}

    ours2 = boxes(net["bootstrap_edges_0.8"])
    f2 = edge_fields(pub["fig2"]["edges"], ours2)
    f2.append(field("box pairs joined in ours and not in Fig. 2", "0",
                    len(ours2 - {tuple(e) for e in pub["fig2"]["edges"]})))
    put("fig2", values={"fields": f2, "tolerance": {"printed": True}})
    ours3 = boxes(net["frequentist_edges"])
    put("fig3.a", values={"fields": edge_fields(pub["fig3a"]["edges"], ours3), "tolerance": {"printed": True}})
    put("fig3.b", values={"fields": edge_fields(pub["fig3b"]["edges"], ours3), "tolerance": {"printed": True}})
    pub3 = {tuple(e) for e in pub["fig3a"]["edges"]} | {tuple(e) for e in pub["fig3b"]["edges"]}
    put("fig3.count", values={"fields": [
        field("box pairs joined by an edge, both panels together", str(len(pub3)), len(ours3)),
        field("edges of Fig. 4a (points at 1)", str(sum(1 for _x, y in pub["fig4"]["a"]["points"] if y > 0.5)), fr["edges"]),
    ], "tolerance": {"printed": True}})

    # --- Figure 6: areas under the published and our ROC curves ---------------------------------------
    fields = []
    for g in ("2.5", "1.5", "0.5"):
        for m in METHODS:
            p = auc_of(pub["fig6"][f"a.{g}"]["curves"][m]["xy"])
            o = sim["gammas"][g]["methods"][m]
            fields.append(field(f"gamma {g}, {m}", f"{p:.2f}", round(o["auc"], 2),
                                noise={"mc_se": o["auc_se"]}))
    put("fig6.auc", values={"fields": fields, "tolerance": {"printed": True}})

    # --- Table 1 against Additional data file 1 ---------------------------------------------------------
    agi = dict(zip(names, an["agi"]))
    put("table1", values={"fields": [
        field(name, acc, (agi[name][:2].capitalize() + agi[name][2:].lower()) if name in agi else "not in the file")
        for name, acc in an["table1"]["rows_list"]], "tolerance": {"printed": True}})

    # --- Table 2 --------------------------------------------------------------------------------------
    t2 = an["table2"]
    fields = []
    for col, label in (("MVA", "MVA pathway"), ("MEP", "Non-mevalonate pathway"), ("both", "Both pathways")):
        ours = set(t2[col]["significant"])
        for p in t2["published"][col]:
            fields.append(field(f"{label}: {TABLE2_NAMES[p]}", "attaches", "attaches" if p in ours else "does not attach"))
        fields.append(field(f"{label}: other pathways that attach", "0", len(ours - set(t2["published"][col]))))
    put("table2", values={"fields": fields, "tolerance": {"printed": True}})

    # --- the text ---------------------------------------------------------------------------------------
    put("text.data", values={"fields": [
        field("GeneChip arrays", "118", an["n"]),
        field("additional genes", "795", an["candidates"]),
        field("pathways of the additional genes", "56", an["candidate_pathways"]),
    ], "tolerance": {"printed": True}})

    put("text.standard", values={"fields": [
        field("edges of the conventional GGM", "178", st["edges"]),
        field("possible edges", "780", len(an["pairs"])),
        field("edges with a bootstrap probability of at least 0.8", "31", st["edges_at_0.8"]),
        field("AACT2 has no edge at that cutoff", "yes", yes(net["aact2_degree_bootstrap_0.8"] == 0)),
    ], "tolerance": {"printed": True}})

    pub_mva7 = sum(1 for a, b in pub["fig3b"]["edges"] if a in MVA7 and b in MVA7)
    put("text.modules", values={"fields": [
        field("DXR, MCT, CMK and MECPS nearly fully connected (at least 4 of 6 pairs)", "yes", yes(net["mep_module_edges"] >= 4)),
        field("AACT1 and HMGR1 joined to that module", "yes", yes(net["aact1_to_mep_module"] > 0 and net["hmgr1_to_mep_module"] > 0)),
        field("AACT1 and HMGR1 have no other edge into the MVA pathway", "yes", yes(not net["aact1_other_mva"] and not net["hmgr1_other_mva"])),
        field("their correlations with the four genes are all negative", "yes", yes(max(net["corr_aact1_mep"] + net["corr_hmgr1_mep"]) < 0)),
        field("edges among AACT2, HMGS, HMGR2, MK, MPDC1, FPPS1 and FPPS2 (as drawn in Fig. 3b)", str(pub_mva7), net["mva7_edges"]),
        field("AACT2, MK, MPDC1 and FPPS2 completely interconnected (pairs joined, of 6)", "6", net["mva4_edges"]),
        field("edges from those four to IPPI1 and to GGPPS12", "yes", yes(net["ippi1_to_mva4"] > 0 and net["ggpps12_to_mva4"] > 0)),
        field("IPPI1 positively correlated with the four", "yes", yes(min(net["corr_ippi1_mva4"]) > 0)),
        field("GGPPS12 negatively correlated with the four", "yes", yes(max(net["corr_ggpps12_mva4"]) < 0)),
        field("AACT2 joined to MK, MPDC1 and FPPS2", "yes", yes(all(net["aact2_frequentist"].values()))),
    ], "tolerance": {"printed": True}})

    tb, ta = np.array(lat["theta_before"]), np.array(lat["theta_after"])
    rises = int((ta - tb > 0.05).sum())
    put("text.theta", values={"fields": [
        field("theta decreases when the 795 genes are attached (no pair rises by more than 0.05)", "yes", yes(rises == 0)),
        field("some pairs drop by more than 0.3", "yes", yes(lat["dropped"] > 0)),
    ], "tolerance": {"printed": True}})

    ag = an["attach_genes"]
    put("text.attach_genes", values={"fields": [
        field(f"{TABLE2_NAMES[p]}: genes the paper names among our top {len(v['named'])}", str(len(v["named"])), len(v["shared"]))
        for p, v in ag.items()], "tolerance": {"printed": True}})

    cl = an["clustering"]["average"]
    put("text.clustering", values={"fields": [
        field(f"downstream genes of the {side} side no nearer to the isoprenoid genes than random genes (average linkage)",
              "yes", yes(cl[side]["share_random_at_most"] > 0.05)) for side in ("MEP", "MVA")],
        "tolerance": {"printed": True}})

    paper_edges = {"2.5": "30.5", "1.5": "49.7", "0.5": "88.3"}
    put("text.simulation", values={"fields": [
        field(f"mean number of edges, gamma {g}", paper_edges[g], round(sim["gammas"][g]["mean_edges"], 1),
              noise={"mc_se": round(sim["gammas"][g]["edges_se"], 3)}) for g in ("0.5", "1.5", "2.5")],
        "tolerance": {"printed": True}})

    found = gal["fdr"]["named_by_paper"]
    put("text.galactose", values={"fields": [
        field("genes that attach significantly well", "13", gal["fdr"]["n_attached"]),
        field("GCY1 among them", "yes", yes("GCY1" in found)),
        field("PCL10 among them", "yes", yes("PCL10" in found)),
        field("of MLF3, YEL057C and YPL066W among them", "3", sum(g in found for g in gal["paper"]["binding_site"])),
    ], "tolerance": {"printed": True}})

    # --- the arithmetic check: the paper's numbers from the paper's own table and figures -----------------
    n1a = sum(1 for _x, y in pub["fig1"]["a"]["points"] if y > 0.5)
    n1c = sum(1 for _x, y in pub["fig1"]["c"]["points"] if y >= 0.8 - 1e-6)
    rows = an["table1"]["rows"]
    checks = [("possible edges among the 40 genes of Table 1", 780, rows * (rows - 1) // 2),
              ("edges of the conventional GGM, counted in Fig. 1a", 178, n1a),
              ("edges at a bootstrap probability of 0.8, counted in Fig. 1c", 31, n1c)]
    hits = sum(e == g for _n, e, g in checks)
    npts = pub["fig1"]["a"]["n_points"]
    put("text.arithmetic", check={
        "passed": hits == len(checks),
        "detail": f"{hits} of {len(checks)} numbers of the text come back from the paper's own table and figures: "
                  + "; ".join(f"{n} {g} (text {e})" for n, e, g in checks)
                  + f". The panels of Figs 1 and 4 each hold {npts} points, which is the number of pairs of 43 genes, "
                    f"not the 780 the caption gives; Fig. 2 draws {len(pub['fig2']['edges'])} edges between its boxes."})

    if pkg is not None:
        put("package", check={"passed": bool(pkg.get("passed")), "detail": pkg.get("detail", "")})

    # --- the claims: each result from a test on our run -----------------------------------------------------
    agm = an["agreement"]
    aucs = {g: {m: sim["gammas"][g]["methods"][m] for m in METHODS} for g in ("2.5", "1.5", "0.5")}
    beat = sum(aucs[g][m]["auc"] > aucs[g]["standard"]["auc"] for g in aucs for m in ("frequentist", "latent"))
    alike = all(abs(aucs[g]["frequentist"]["auc"] - aucs[g]["latent"]["auc"]) < 0.02 for g in aucs)
    mod = items["text.modules"]["values"]["fields"]
    mod_hits = sum(str(f["expected"]) == str(f["observed"]) for f in mod)
    c4 = [("MEP", "Plastoquinonebiosynthesis"), ("MEP", "Carotenoidbiosynthesis"), ("MEP", "PorphyrinChlorophyllmetabolism"),
          ("MVA", "Plastoquinonebiosynthesis"), ("MVA", "Phytosterolbiosynthesis")]
    c4_hits = sum(p in t2[col]["significant"] for col, p in c4)
    n_named = len(found)
    three = all(net["aact2_frequentist"].values())
    n_far = sum(cl[side]["share_random_at_most"] > 0.05 for side in ("MEP", "MVA"))
    results = {
        "c1": ("holds" if agm["auc_frequentist"] > agm["auc_standard"] and agm["spearman_theta"] > agm["spearman_bootstrap"] else "fails",
               f"area under the curve of |correlation| for the edges: frequentist {agm['auc_frequentist']:.3f}, "
               f"conventional {agm['auc_standard']:.3f}; rank correlation with |correlation|: theta "
               f"{agm['spearman_theta']:.3f}, bootstrap probability {agm['spearman_bootstrap']:.3f}"),
        "c2": ("holds" if st["edges"] > 3 * fr["edges"] and net["aact2_degree_bootstrap_0.8"] == 0 and three else
               "partly" if three else "fails",
               f"conventional GGM {st['edges']} edges, frequentist {fr['edges']}; AACT2 has "
               f"{net['aact2_degree_bootstrap_0.8']} edges at a bootstrap probability of 0.8 and all three of MK, MPDC1 "
               f"and FPPS2 in the frequentist graph: {yes(three)}"),
        "c3": ("holds" if mod_hits == len(mod) else "partly" if mod_hits >= len(mod) / 2 else "fails",
               f"{mod_hits} of {len(mod)} statements about the two modules hold on our graph"),
        "c4": ("holds" if rises == 0 and lat["dropped"] > 0 else "partly" if np.median(ta - tb) <= 0 else "fails",
               f"{rises} of {len(tb)} pairs rise by more than 0.05; {lat['dropped']} drop by more than 0.3"),
        "c5": ("holds" if c4_hits == len(c4) else "partly" if c4_hits else "fails",
               f"{c4_hits} of {len(c4)} pathway links of the text are significant on our run: "
               + ", ".join(f"{TABLE2_NAMES[p]} to {col} {yes(p in t2[col]['significant'])}" for col, p in c4)),
        "c6": ("holds" if beat == 6 and alike else "partly" if beat >= 3 else "fails",
               "area under the ROC curve (conventional, pairwise, frequentist, latent): "
               + "; ".join(f"gamma {g}: " + ", ".join(f"{aucs[g][m]['auc']:.3f}" for m in METHODS) for g in aucs)),
        "c7": ("holds" if n_named == 5 else "partly" if n_named else "fails",
               f"{gal['fdr']['n_attached']} genes attach; of GCY1, PCL10, MLF3, YEL057C and YPL066W, ours has "
               f"{', '.join(g for g in found if g != 'YMR318C') or 'none'}"),
        "c8": ("holds" if n_far == 2 else "partly" if n_far else "fails",
               "share of 1,000 random gene sets at least as near to the isoprenoid genes as the downstream genes: "
               + "; ".join(f"{link} linkage MEP {v['MEP']['share_random_at_most']:.3f}, MVA {v['MVA']['share_random_at_most']:.3f}"
                           for link, v in an["clustering"].items())),
    }
    claims = []
    for cl in notes["claims"]:
        r, detail = results[cl["id"]]
        claims.append({**cl, "result": r, "detail": detail})

    final = []
    for i in notes["items"]:
        it = items[i["id"]]
        ref = it.pop("cause_ref", None)
        if ref:
            it["cause"] = causes[ref]
        final.append(it)
    doc = {"schema": "paper2repro/results/v1", "paper": notes["paper"], "run": notes["run"],
           "session": notes["session"], "skill": notes["skill"], "items": final, "claims": claims}
    Path(out).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {out} with {len(final)} items and {len(claims)} claims")


if __name__ == "__main__":
    main(*sys.argv[1:9])
