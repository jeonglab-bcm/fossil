#!/usr/bin/env python3
"""Compare our run with the paper: every printed value and every scored figure panel.

  compare.py PAPER_VALUES OUT_DIR

Reads OUT_DIR/clinical.json, models.json, table3.json and fig/pixel_scores.json and writes
OUT_DIR/comparison.json: one entry per results.json item with its method and its values, pixels
or check, and outputs; the tests of the paper's conclusions ("claims"); and "facts", the numbers
of this run that the prose of results_notes.json quotes. Labels, sources, assumptions and causes
are in results_notes.json.

Every value is compared at its printed precision (half a unit in the last printed digit). A value
of a LASSO model also carries the noise of the cross-validation as far as we could measure it: the
spread of the value over the penalties that the rule (median of the 250 runs, rounded to an
integer) gives on 200 bootstrap resamples of the runs (models.json "noise"). Where every resample
gives the same penalty there is no band and the printed digits decide.
"""
import json
import math
import re
import sys
from pathlib import Path

pv = json.load(open(sys.argv[1]))
out = Path(sys.argv[2])
clin = json.load(open(out / "clinical.json"))
mod = json.load(open(out / "models.json"))
t3 = json.load(open(out / "table3.json"))
ds = json.load(open(out / "datasets.json"))
px = json.load(open(out / "pixel_scores.json"))
items = {}
NOISE = mod.get("noise", {})
facts = {}


def sig(v, n=6):
    return None if v is None else float(f"{v:.{n}g}")


def field(name, expected, observed, tol=None, noise=None):
    f = {"name": name, "expected": expected, "observed": observed}
    if tol is not None:
        f["tolerance"] = tol
    if noise is not None:
        f["noise"] = noise
    return f


def runs(key):
    """The value over the alternative penalties of its model, when they give more than one value."""
    raw = NOISE.get(key, [])
    v = [float(f"{x:.4g}") for x in (raw if isinstance(raw, list) else [raw]) if isinstance(x, (int, float))]
    return {"runs": v} if len(set(v)) >= 2 else None


def pfield(name, printed, ours, key=None):
    """A p-value against its printed digits ('6.25e-12' allows 0.005e-12)."""
    return field(name, printed, None if ours in (None, "NA") else sig(float(ours), 3), noise=runs(key) if key else None)


def fmt_p(p):
    return "none" if p in (None, "NA") else f"{float(p):.2g}"


def values(fields, tol=None):
    return {"method": "values", "values": {"fields": fields, "tolerance": tol or {"printed": True}}}


# Table 1: counts at printed precision; percentages within 1 point (the paper's rounding is not
# consistent: Ivshina 89 of 249 = 35.7% is printed 35%, Desmedt 64 of 198 = 32.3% is printed 33%)
for s, exp in pv["table1"].items():
    ours = clin["table1"][s]
    fs = []
    for k, e in exp.items():
        o = ours.get(k)
        m = re.match(r"(\d+) \((\d+)%\)", e)
        mo = re.match(r"(\d+) \((\d+)%\)", o) if o else None
        if m:
            n = int(clin["table1"][s]["patients"])
            fs.append(field(f"{k}, count", m.group(1), mo.group(1) if mo else None))
            fs.append(field(f"{k}, %", m.group(2), round(100 * int(mo.group(1)) / n, 2) if mo else None, {"abs": 1}))
        else:
            fs.append(field(k, e, o.split(" ")[0] if o else None))
    items[f"table1.{s}"] = values(fs)

items["fig1.A.chisq"] = values([field(k, v, sig(clin["fig1_chisq"][k])) for k, v in pv["fig1_chisq"].items()])
items["fig3.chisq"] = values([field(k, v, sig(clin["fig1_chisq"][k])) for k, v in pv["fig3_chisq"].items()])
items["fig1.logrank"] = values([field(k, v, sig(clin["fig1_logrank"][k])) for k, v in pv["fig1_logrank"].items()])
items["fig1.A.pam50_groups"] = values([pfield("chi-square p, PAM50 clusters against relapse",
    pv["fig1_pam50_groups"], mod["fig1a"]["chisq_pam50_groups"])])
items["fig3.values"] = values([
    pfield("chi-square p, PDS clusters against relapse", pv["fig3"]["chisq_pds_groups"], mod["fig3"]["chisq_pds_groups"]),
    field("correlation of median PDS with relapse", pv["fig3"]["cor_median_pds"], sig(mod["fig3"]["cor_median_pds"], 4)),
    field("correlation of median PAM50 expression with relapse", pv["fig3"]["cor_median_pam50"], sig(mod["fig3"]["cor_median_pam50"], 4))])
items["table2.clinical_univariate"] = values([field(k, pv["table2_clinical"][kk][2], sig(clin["table2_clinical_univariate"][k]))
    for k, kk in (("LN", "node"), ("size", "size_mm"), ("grade", "grade"), ("p53", "p53"))])

# Table 2, genomic model: is each of the paper's 15 pathways selected, with what coefficient
g = mod["genomic"]
fs = []
for pw, (c, hr, p) in pv["table2_genomic"].items():
    fs.append(field(f"{pw} selected", "yes", "yes" if pw in g["coefficients"] else "no"))
    fs.append(field(f"{pw} coefficient", c, sig(g["coefficients"].get(pw, 0.0))))
items["table2.genomic"] = values(fs)
items["table2.genomic_univariate"] = values([
    pfield(f"{pw} univariate p", p, mod["variant_paper_coefficients"]["univariate_p"].get(pw))
    for pw, (c, hr, p) in pv["table2_genomic"].items()])
cm = mod["clinical"]
fs = []
for k, (c, hr, p) in pv["table2_clinical"].items():
    fs.append(field(f"{k} selected", "yes", "yes" if k in cm["coefficients"] else "no"))
    fs.append(field(f"{k} coefficient", c, sig(cm["coefficients"].get(k, 0.0), 7), noise=runs(f"clinical.coef.{k}")))
fs.append(field("other features selected", "none", ", ".join(sorted(set(cm["coefficients"]) - set(pv["table2_clinical"]))) or "none"))
items["table2.clinical"] = values(fs)
bm = mod["combined"]
items["table2.combined"] = values([
    field("genomic-model pathways kept", "10", str(bm["genomic_pathways_kept"])),
    field("lymph node selected", "yes", "yes" if "node" in bm["coefficients"] else "no"),
    field("tumour size selected", "yes", "yes" if "size_mm" in bm["coefficients"] else "no"),
    field("grade selected", "no", "yes" if "grade" in bm["coefficients"] else "no"),
    field("p53 selected", "no", "yes" if "p53" in bm["coefficients"] else "no")])

def pa(ps, aucs, get, key):
    fs = []
    for k, v in ps.items():
        fs.append(pfield(f"{k} log-rank p", v, get(k)["p"], key(k) + ".p"))
    for k, v in aucs.items():
        fs.append(field(f"{k} AUC", v, sig(get(k)["auc"], 4), noise=runs(key(k) + ".auc")))
    return values(fs)

items["fig4.values"] = pa(pv["fig4"]["p"], pv["fig4"]["auc"], lambda k: g["sets"][k], lambda k: f"genomic.{k}")
items["fig5.values"] = pa(pv["fig5"]["p"], pv["fig5"]["auc"],
                          lambda k: mod["fig5"][k.split("_")[0]][k.split("_")[1]], lambda k: f"fig5.{k}")
items["fig6.values"] = pa(pv["fig6"]["p"], pv["fig6"]["auc"], lambda k: mod["fig6"].get(k, {"p": None, "auc": None}),
                          lambda k: ".".join(k.split("_")))

# NKI70 has no random step: its two numbers are held to the printed digits
if "nki70" in mod:
    items["figS3.nki70"] = values([pfield("NKI70 log-rank p", pv["nki70"]["p"], mod["nki70"]["p"]),
                                   field("NKI70 AUC", pv["nki70"]["auc"], sig(mod["nki70"]["auc"], 4))])

# Claims about orderings and LOOCV t-tests
f5 = mod["fig5"]
# a model without a p-value (no feature kept) is not better than anything
lt = lambda a, b: a is not None and b is not None and a < b
better = [s for s in f5 if f5[s]["pathway"]["auc"] > f5[s]["gene"]["auc"] and lt(f5[s]["pathway"]["p"], f5[s]["gene"]["p"])]
items["text.fig5_claim"] = {"method": "check", "check": {"passed": len(better) == 4,
    "detail": f"pathway-based better than gene-based (lower p and higher AUC) in {len(better)} of 4 sets: {', '.join(better) or 'none'}"}}
loo = mod["loo"]
s2 = [s for s in ("miller", "pawitan", "ivshina", "desmedt")
      if lt(loo[f"S2_{s}"]["t_p_auc"], 0.001) and lt(loo[f"S2_{s}"]["t_p_mlog10p"], 0.001)
      and loo[f"S2_{s}"]["pathway_median_auc"] > loo[f"S2_{s}"]["gene_median_auc"]]
items["figS2.claim"] = {"method": "check", "check": {"passed": len(s2) == 4,
    "detail": f"LOOCV: pathway-based above gene-based with t-test p < 0.001 for both p and AUC in {len(s2)} of 4 sets"}}
f6 = mod["fig6"]
order = []
order_parts = []
for s in ("miller", "ivshina"):
    if all(f"{m}_{s}" in f6 for m in ("combined", "genomic", "clinical")):
        by_auc = f6[f"combined_{s}"]["auc"] > f6[f"genomic_{s}"]["auc"] > f6[f"clinical_{s}"]["auc"]
        by_p = f6[f"combined_{s}"]["p"] < f6[f"genomic_{s}"]["p"] < f6[f"clinical_{s}"]["p"]
        order_parts.append(f"{s} by AUC {'yes' if by_auc else 'no'}, by p {'yes' if by_p else 'no'}")
        order.append(f"{s} {'yes' if by_auc and by_p else 'no'}")
items["text.fig6_claim"] = {"method": "check", "check": {"passed": all(o.endswith("yes") for o in order) and len(order) == 2,
    "detail": "combined, then genomic, then clinical, by AUC and by log-rank p (as the paper's Fig. 6 has it): " + "; ".join(order_parts)}}
s4 = []
s4_parts = []
for s in ("miller", "ivshina"):
    k = f"S4_{s}"
    if k in loo:
        L = loo[k]
        by_auc = (L["t_p_combined_vs_pathway_auc"] < 0.001 and L["t_p_pathway_vs_clinic_auc"] < 0.001
                  and L["combined"]["median_auc"] > L["pathway"]["median_auc"] > L["clinic"]["median_auc"])
        by_p = (L["t_p_combined_vs_pathway_mlog10p"] < 0.001 and L["t_p_pathway_vs_clinic_mlog10p"] < 0.001
                and L["combined"]["median_mlog10p"] > L["pathway"]["median_mlog10p"] > L["clinic"]["median_mlog10p"])
        s4_parts.append(f"{s} by AUC {'yes' if by_auc else 'no'}, by p {'yes' if by_p else 'no'}")
        s4.append(f"{s} {'yes' if by_auc and by_p else 'no'}")
items["figS4.claim"] = {"method": "check", "check": {"passed": len(s4) == 2 and all(x.endswith("yes") for x in s4),
    "detail": "LOOCV: combined above pathway above clinical, for the AUC and for -log10 p, each with t-test p < 0.001 (the two panels of Fig. S4): "
              + ("; ".join(s4_parts) or "not evaluable")}}
s1 = mod["s1"]
med = s1["median_auc"]
ordered = med["1/2"] > med["1/4"] > med["1/8"] > med["1/16"]
inrange = s1["auc_range"][0] >= 0.69 - 0.005 and s1["auc_range"][1] <= 0.81 + 0.005
items["figS1.claim"] = {"method": "check", "check": {"passed": bool(ordered and s1["t_p_half_vs_quarter"] < 0.05 and inrange),
    "detail": (f"median AUC 1/2 {med['1/2']:.3f}, 1/4 {med['1/4']:.3f}, 1/8 {med['1/8']:.3f}, 1/16 {med['1/16']:.3f}; "
               f"1/2 against 1/4 t-test p {s1['t_p_half_vs_quarter']:.3g}; AUC range {s1['auc_range'][0]:.3f} to {s1['auc_range'][1]:.3f} "
               "(paper: decreasing, p < 0.05, 0.69 to 0.81)")}}

# Figs S1, S2 and S4 are boxplots; their medians were read off the published pictures
# (experiments/boxplot_medians.txt, typed into paper_values.json) and are set against the medians
# of our runs: AUCs to three decimals, -log10 p to one.
r3 = lambda v: None if v is None else round(v, 3)
r1 = lambda v: None if v is None else round(v, 1)
items["figS1"] = values([field(f"median AUC, {k} of the pathways", v, r3(med[k])) for k, v in pv["figS1_medians"].items()])
fs = []
for s in ("miller", "pawitan", "ivshina", "desmedt"):
    L = loo[f"S2_{s}"]
    for m in ("pathway", "gene"):
        fs.append(field(f"{s}, {m}-based: median -log10 p", pv["figS2_medians"][s][m][0], r1(L[f"{m}_median_mlog10p"])))
        fs.append(field(f"{s}, {m}-based: median AUC", pv["figS2_medians"][s][m][1], r3(L[f"{m}_median_auc"])))
items["figS2"] = values(fs)
fs = []
for s in ("miller", "ivshina"):
    for m in ("pathway", "combined", "clinic"):
        L = loo.get(f"S4_{s}", {}).get(m, {})
        fs.append(field(f"{s}, {m}: median -log10 p", pv["figS4_medians"][s][m][0], r1(L.get("median_mlog10p"))))
        fs.append(field(f"{s}, {m}: median AUC", pv["figS4_medians"][s][m][1], r3(L.get("median_auc"))))
items["figS4"] = values(fs)
s4pub = pv["figS4_medians"]["miller"]
facts["figS4_published_miller_pathway_above_clinic_by_p"] = "yes" if float(s4pub["pathway"][0]) > float(s4pub["clinic"][0]) else "no"


# Statements of the text against the paper's own tables and figure titles: an arithmetic check that
# says nothing about our run. expected is what the text says, observed what the paper's own tables
# and figure titles give; a statement that its own numbers contradict is an exception (paper_error).
t1 = pv["table1"]
f4p, f4a, f5p, f5a, f6p, f6a = (pv["fig4"]["p"], pv["fig4"]["auc"], pv["fig5"]["p"], pv["fig5"]["auc"],
                                pv["fig6"]["p"], pv["fig6"]["auc"])
F = float
yn = lambda ok: "yes" if ok else "no"
t2c = pv["table2_clinical"]
n_test = int(t1["pawitan"]["patients"]) + int(t1["ivshina"]["patients"]) + int(t1["desmedt"]["patients"])
stated = [  # name, what the text says, what its tables and figures give, evidence when they disagree
    ("test sets hold 'around 600 samples, 2.5 times the size' of the training set (Table 1: 606 and 236)", "2.5",
     round(n_test / int(t1["miller"]["patients"]), 2),
     "Table 1 gives 159 + 249 + 198 = 606 test patients and 236 training patients, 2.57 times; 2.5 holds only for the rounded 600"),
    ("every test set has log-rank p < 0.0005 (Fig. 4 titles)", "yes", yn(all(F(f4p[k]) < 5e-4 for k in ("pawitan", "ivshina", "desmedt"))), ""),
    ("average test AUC (Fig. 4E: 0.73, 0.67, 0.65)", "0.68", round(sum(F(f4a[k]) for k in ("pawitan", "ivshina", "desmedt")) / 3, 4), ""),
    ("genomic model's AUC on Ivshina, Discussion and Fig. 6G against Fig. 4E and its text", f6a["genomic_ivshina"], f4a["ivshina"],
     "the same model on the same data set has AUC 0.67 in Fig. 4E and its text, and 0.68 in Fig. 6G and the Discussion"),
    ("pathway-based better than gene-based on all four sets, by p and AUC (Fig. 5 titles)", "yes",
     yn(all(F(f5p[f"{s}_pathway"]) < F(f5p[f"{s}_gene"]) and F(f5a[f"{s}_pathway"]) > F(f5a[f"{s}_gene"])
            for s in ("miller", "pawitan", "ivshina", "desmedt"))), ""),
    ("Miller pathway-based model's p in the text on Fig. 5B against the title of Fig. 5B", "6.25e-12", f5p["miller_pathway"],
     "the text gives 6.25e-12 'for the pathway-based model (Figure 5B)'; the panel's title prints 2.85e-11 (6.25e-12 is Fig. 4A, cut at the 3rd quartile)"),
    ("combined p at least 3 orders of magnitude below genomic and clinical, on both sets (Fig. 6 titles)", "yes",
     yn(all(math.log10(F(f6p[f"{m}_{s}"])) - math.log10(F(f6p[f"combined_{s}"])) >= 3
            for s in ("miller", "ivshina") for m in ("genomic", "clinical"))), ""),
    ("clinical model 'less significant than the pathway-based genomic features by two orders of magnitude' (Fig. 6E 2.21e-10, Fig. 6A 6.25e-12)", "2",
     round(math.log10(F(f6p["clinical_miller"])) - math.log10(F(f6p["genomic_miller"])), 2), ""),
    ("AUC combined > genomic > clinical on both sets (Fig. 6G)", "yes",
     yn(all(F(f6a[f"combined_{s}"]) > F(f6a[f"genomic_{s}"]) > F(f6a[f"clinical_{s}"]) for s in ("miller", "ivshina"))), ""),
    ("combined model's AUC on Ivshina, Discussion against Fig. 6G", "0.79", f6a["combined_ivshina"],
     "the Discussion gives 'AUC = 0.79 and p-value = 1.12e-7 in test data set 2' for the combined model; Fig. 6G and the Results give 0.71"),
    ("Table 2 hazard ratio = exp(coefficient), all 19 rows", "yes",
     yn(all(abs(math.exp(F(c)) - F(h)) <= 5e-6 * max(1, F(h)) for c, h, _ in list(pv["table2_genomic"].values()) + list(t2c.values()))), ""),
    ("the combined model keeps ten of the fifteen pathways (Table 2 stars)", "10", str(len(pv["table2_combined_starred"])), ""),
    ("clinical model's coefficient of tumour size, text against Table 2", "0.27", F(t2c["size_mm"][0]), ""),
    ("clinical model's coefficient of lymph node, text against Table 2", "0.36", F(t2c["node"][0]),
     "the text gives 0.36 for lymph node; Table 2 prints 0.375874, which rounds to 0.38"),
    ("univariate Cox p of tumour size, text against Table 2", "1.92e-7", t2c["size_mm"][2],
     "the text's 'p-values (1.92e-7 and 4.93e-8) in the univariate Cox-PH models' are the log-rank p-values of Fig. 1E and 1B; Table 2's univariate Cox p of size is 6.03e-7"),
    ("univariate Cox p of lymph node, text against Table 2", "4.93e-8", t2c["node"][2],
     "as for tumour size: 4.93e-8 is the log-rank p of Fig. 1B; Table 2's univariate Cox p of lymph node is 4.46e-7"),
    ("'our model captures about 1/3 of the gene-level information': over 3200 of over 10,000 expressed genes is 0.32, within 0.05 of 1/3",
     "yes", yn(abs(3200 / 10000 - 1 / 3) <= 0.05), ""),
]
fs = [field(nm, e, o) for nm, e, o, _ in stated]
arith = values(fs)
def printed_tol(e):
    """Half a unit in the last printed digit, as check_results.py counts it."""
    e = str(e).lower()
    mant, _, ex = e.partition("e")
    dec = len(mant.split(".")[1]) if "." in mant else 0
    return 0.5 * 10 ** ((int(ex) if ex else 0) - dec)


def as_printed(e, o):
    try:
        return abs(F(e) - F(o)) <= printed_tol(e) + 1e-12
    except (TypeError, ValueError):
        return str(e) == str(o)


miss = [(nm, ev) for nm, e, o, ev in stated if not as_printed(e, o)]
arith["values"]["exceptions"] = [{"field": nm, "category": "paper_error", "evidence": ev or "the paper's own tables contradict the statement"}
                                 for nm, ev in miss]
items["text.arithmetic"] = arith
facts["arith_n"] = len(stated)
facts["arith_miss"] = len(miss)

# The same claims on our run
g4 = mod["genomic"]["sets"]
ours_claims = [
    field("every test set log-rank p < 0.0005 (Fig. 4)", "yes",
          "yes" if all(g4[k]["p"] < 5e-4 for k in ("pawitan", "ivshina", "desmedt")) else "no"),
    field("average test AUC (Fig. 4E)", "0.68", round(sum(g4[k]["auc"] for k in ("pawitan", "ivshina", "desmedt")) / 3, 4),
          noise=runs("genomic.mean_test_auc")),
    field("combined p at least 3 orders of magnitude below genomic and clinical, both sets (Fig. 6)", "yes",
          "yes" if all(f"{m}_{s}" in f6 and f"combined_{s}" in f6
                       and math.log10(f6[f"{m}_{s}"]["p"]) - math.log10(f6[f"combined_{s}"]["p"]) >= 3
                       for s in ("miller", "ivshina") for m in ("genomic", "clinical")) else "no"),
]
items["text.main_claims"] = values(ours_claims)

# Table 3, genomic model columns
fs = []
for gname, (cg, cc, wg, wc) in pv["table3"].items():
    ours = t3["genes"].get(gname, {"count": 0, "weighted": 0.0})
    fs.append(field(f"{gname} count", str(cg), str(ours["count"])))
    fs.append(field(f"{gname} weighted", wg, round(ours["weighted"], 9), {"abs": 1e-5}))
items["table3.genomic"] = values(fs)
# The genes shared by the two models' pathways. The combined model's pathways are known only as
# the ten starred ones of Table 2, so ours is a lower bound (experiments/table3_combined.txt).
sh = t3["shared"]
items["table3.shared_genes"] = values([
    field("genes of the genomic model's 15 pathways that are also in a pathway of the combined model (ours: in one of the ten starred pathways)",
          "265", str(sh["genes_also_in_starred_pathways"])),
    field(f"share of the genomic model's genes kept by the combined model, in % ('about 60%': within 5 points; ours of {sh['genes_in_genomic_pathways']} genes)",
          "60", round(100 * sh["share"], 1), {"abs": 5})])

# Gene coverage (Discussion). The Miller series matrix holds natural logs of MAS5 signals (mean of
# all values ln 500); the paper's cutoff is in log2, so the counts are taken on values / ln 2.
cov = t3["coverage"]
items["text.coverage"] = values([
    field("pathways", "403", str(cov["pathways"])),
    field(f"over 4500 genes in the pathways (ours {cov['genes_in_pathways']})", "yes", yn(cov["genes_in_pathways"] > 4500)),
    field(f"over 3200 of them expressed, mean log2 > 7 (ours {cov['log2']['genes_in_pathways_expressed']})", "yes",
          yn(cov["log2"]["genes_in_pathways_expressed"] > 3200)),
    field(f"over 14,000 genes on the U133A array (ours {cov['genes_on_array']})", "yes", yn(cov["genes_on_array"] > 14000)),
    field(f"over 10,000 of them expressed (ours {cov['log2']['genes_on_array_expressed']})", "yes",
          yn(cov["log2"]["genes_on_array_expressed"] > 10000)),
    field("share of the expressed genes that are in the pathways ('about 1/3': within 0.05)", "0.33",
          round(cov["log2"]["share_of_expressed_genes_covered"], 3), {"abs": 0.05})])

# Pixel-scored panels: our curves are drawn on a copy of the published picture
for pid, r in px.items():
    items[pid] = {"method": "pixels", "pixels": r["pixels"], "layout": {"drawn_on_published": True},
                  "outputs": [f"figure-reproduction/output/fig{r['figure']}_ours.png",
                              f"figure-reproduction/output/fig{r['figure']}_overlay.png"]}

# The paper's conclusions, each tested on our run. holds: the test passes everywhere it is made;
# fails: nowhere; partly: in between. Each test is a rule written here, at the paper's own
# threshold where the paper gives one; "detail" holds the numbers of this run.
def grade(passed, total):
    return "holds" if passed == total else "fails" if passed == 0 else "partly"

claims = {}
tests4 = [g4[k]["p"] is not None and g4[k]["p"] < 5e-4 for k in ("pawitan", "ivshina", "desmedt")]
tests4_05 = [g4[k]["p"] is not None and g4[k]["p"] < 0.05 for k in ("pawitan", "ivshina", "desmedt")]
shared_arrays = ds["miller_ivshina_shared_tumours"]
claims["predictive_on_test_sets"] = {
    "test": "the genomic model trained on Miller separates the risk groups of each of the three test sets at the paper's threshold (log-rank p < 0.0005 at the Miller cutoff)",
    "result": grade(sum(tests4), 3),
    "detail": "; ".join(f"{k} p {fmt_p(g4[k]['p'])}, AUC {g4[k]['auc']:.2f}" for k in ("pawitan", "ivshina", "desmedt"))
              + f"; p < 0.0005 on {sum(tests4)} of 3 test sets ({', '.join(k for k, t in zip(('pawitan', 'ivshina', 'desmedt'), tests4) if t) or 'none'}), "
              + f"p < 0.05 on {sum(tests4_05)} of 3; Ivshina shares {shared_arrays} of its {clin['table1']['ivshina']['patients']} arrays with the training set"}
facts["test_sets_p0005"] = sum(tests4)
facts["test_sets_p0005_names"] = ", ".join(k.capitalize() for k, t in zip(("pawitan", "ivshina", "desmedt"), tests4) if t) or "none"
facts["test_sets_p05"] = sum(tests4_05)
claims["pathway_beats_gene"] = {
    "test": "on each of the four data sets the pathway-based model has the lower log-rank p and the higher AUC than the gene-based model, and the leave-one-out comparison agrees (t-test p < 0.001)",
    "result": grade(len(set(better) & set(s2)), 4),
    "detail": f"lower p and higher AUC on {len(better)} of 4 sets ({', '.join(better) or 'none'}); leave-one-out on {len(s2)} of 4 ({', '.join(s2) or 'none'})"}
orders = {f"{m}_{s}": math.log10(f6[f"{m}_{s}"]["p"]) - math.log10(f6[f"combined_{s}"]["p"])
          for s in ("miller", "ivshina") for m in ("genomic", "clinical") if f"{m}_{s}" in f6 and f"combined_{s}" in f6}
claims["combined_beats_single"] = {
    "test": "the combined model's log-rank p is at least three orders of magnitude below the genomic model's and the clinical model's, on Miller and on Ivshina (four comparisons)",
    "result": grade(sum(v >= 3 for v in orders.values()), 4),
    "detail": "orders of magnitude below: " + ", ".join(f"{k.replace('_', ' on ')} {v:.1f}" for k, v in orders.items())
              + "; AUC " + ", ".join(f"{k.replace('_', ' ')} {f6[k]['auc']:.2f}" for k in sorted(f6))
              + "; combined, then genomic, then clinical: " + "; ".join(order_parts)}
for k, v in orders.items():
    facts[f"orders_{k}"] = round(v, 2)
f3 = mod["fig3"]
f3o = mod["fig3_our_pathways"]
pam_p = mod["fig1a"]["chisq_pam50_groups"]
t3a = [f3["chisq_pds_groups"] < pam_p, f3["cor_median_pds"] > f3["cor_median_pam50"]]
t3b = [f3o["chisq_pds_groups"] < pam_p, f3o["cor_median_pds"] > f3["cor_median_pam50"]]
claims["pathways_beat_pam50"] = {
    "test": "the two clusters of the selected pathways' scores are more strongly associated with relapse than the two PAM50 clusters (lower chi-square p), and the median score correlates more with relapse than the median PAM50 expression; on the paper's 15 pathways and on the pathways our model selects",
    "result": grade(sum(t3a) + sum(t3b), 4),
    "detail": (f"paper's 15 pathways on our scores: cluster p {fmt_p(f3['chisq_pds_groups'])} against PAM50's {fmt_p(pam_p)}, "
               f"correlation {f3['cor_median_pds']:.3f} against PAM50's {f3['cor_median_pam50']:.3f}; our model's pathways: "
               f"cluster p {fmt_p(f3o['chisq_pds_groups'])}, correlation {f3o['cor_median_pds']:.3f}")}
facts["s1_median_drop"] = round(med["1/2"] - med["1/16"], 4)
tests1 = [bool(ordered), bool(s1["t_p_half_vs_quarter"] < 0.05)]
claims["fewer_pathways_lower_auc"] = {
    "test": "with 1/2, 1/4, 1/8 and 1/16 of the pathways the median AUC of the 18 models falls at every step, and the AUCs with 1/2 and with 1/4 differ (t-test p < 0.05)",
    "result": grade(sum(tests1), 2),
    "detail": (f"median AUC 1/2 {med['1/2']:.3f}, 1/4 {med['1/4']:.3f}, 1/8 {med['1/8']:.3f}, 1/16 {med['1/16']:.3f}; "
               f"1/2 against 1/4 t-test p {s1['t_p_half_vs_quarter']:.2g}")}
if "nki70" in mod:
    nk = mod["nki70"]
    gmil = g["sets"]["miller"]
    t5 = [gmil["p"] < nk["p"], gmil["auc"] > nk["auc"]]
    claims["beats_nki70"] = {
        "test": "on the training set the pathway-based model has a lower log-rank p and a higher AUC than NKI70 (the pathway model is fitted on these patients, NKI70 is not)",
        "result": grade(sum(t5), 2),
        "detail": f"pathway model p {fmt_p(gmil['p'])}, AUC {gmil['auc']:.2f}; NKI70 p {fmt_p(nk['p'])}, AUC {nk['auc']:.2f}"}

# Numbers of this run that the prose of results_notes.json quotes (facts.py)
up = mod["variant_paper_coefficients"]["univariate_p"]
t2g = pv["table2_genomic"]
facts["uni_lt05"] = sum(up[k] < 0.05 for k in t2g if k in up)
facts["uni_10x_weaker"] = sum(up[k] > 10 * F(t2g[k][2]) for k in t2g if k in up)
facts["uni_within_10x"] = sum(F(t2g[k][2]) / 10 <= up[k] <= 10 * F(t2g[k][2]) for k in t2g if k in up)
facts["mean_test_auc"] = round(sum(g4[k]["auc"] for k in ("pawitan", "ivshina", "desmedt")) / 3, 3)
facts["fig5_better"] = ", ".join(s.capitalize() for s in better) or "none"
facts["fig5_better_n"] = len(better)
facts["s2_better"] = ", ".join(s.capitalize() for s in s2) or "none"
facts["s2_better_n"] = len(s2)
# Table 1 percentages: how many are the rounded share of the count, how many only within one point
exact_pct = near_pct = 0
for s_, it in ((k[7:], v) for k, v in items.items() if k.startswith("table1.")):
    n_ = int(clin["table1"][s_]["patients"])
    cnt = {f["name"][:-7]: int(f["observed"]) for f in it["values"]["fields"] if f["name"].endswith(", count") and f["observed"] is not None}
    for f in it["values"]["fields"]:
        if f["name"].endswith(", %") and f["observed"] is not None:
            if round(100 * cnt[f["name"][:-3]] / n_) == int(f["expected"]):
                exact_pct += 1
            elif abs(f["observed"] - F(f["expected"])) <= 1:
                near_pct += 1
facts["pct_rounded"] = exact_pct
facts["pct_within_one_point"] = near_pct
if "nki70" in mod:
    nv = [v for v in mod["nki70"].get("variants", []) if v["p"] is not None]
    facts["nki_variants"] = len(mod["nki70"].get("variants", []))
    facts["nki_variants_p_as_printed"] = sum(as_printed(pv["nki70"]["p"], v["p"]) for v in nv)
    facts["nki_variants_auc_as_printed"] = sum(as_printed(pv["nki70"]["auc"], v["auc_score"]) or
                                               (v["auc_binary"] is not None and as_printed(pv["nki70"]["auc"], v["auc_binary"])) for v in nv)
    facts["nki_variants_both_as_printed"] = sum(
        as_printed(pv["nki70"]["p"], v["p"]) and (as_printed(pv["nki70"]["auc"], v["auc_score"]) or
        (v["auc_binary"] is not None and as_printed(pv["nki70"]["auc"], v["auc_binary"]))) for v in nv)
    pick = lambda c, st, cut: next(v for v in mod["nki70"]["variants"] if v["correlation"] == c and v["genes_standardized"] == st and v["cutoff"] == cut)
    for name, v in (("spearman_m04", pick("spearman", True, -0.4)), ("pearson_m03", pick("pearson", True, -0.3)),
                    ("pearson_raw_m03", pick("pearson", False, -0.3)), ("spearman_m02", pick("spearman", True, -0.2))):
        for k in ("n_poor", "p", "auc_score", "auc_binary"):
            facts[f"nki_{name}_{k}"] = v[k]
hi = clin["fig1_variants"]["size_cut_grid"]
facts["size_grid_pairs"] = hi["pairs_tried"]
facts["size_grid_hits"] = hi["pairs_giving_printed_p"]
facts["fig6_order"] = "; ".join(order_parts)
facts["s4_order"] = "; ".join(s4_parts)
facts["claims_n"] = len(claims)
for r_ in ("holds", "partly", "fails"):
    facts[f"claims_{r_}"] = sum(c["result"] == r_ for c in claims.values())
for cid, c in claims.items():
    facts[f"claim_{cid}"] = {"holds": "holds", "partly": "holds in part", "fails": "does not hold"}[c["result"]]

item_list = [dict(key=k.replace(".", "_"), **v) for k, v in items.items()]
(out / "comparison.json").write_text(json.dumps({"items": items, "item_list": item_list, "claims": claims, "facts": facts}, indent=1) + "\n")
print(f"{len(items)} items")
