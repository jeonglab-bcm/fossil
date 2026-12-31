"""Run the method of Kato et al. 2004 on the paper's data with the package combireg.

Usage: analyze.py DOWNLOADS PUBLISHED_DIR OUT_JSON [--variant NAME] [--no-published]

Steps (the paper's Fig. 1a-d):
  1. over-represented single motifs for each of 113 regulators x 6 gene sets;
  2. over-represented combinations of up to three of those motifs in each phase;
  3. the coherence (ASD score) of the expression of the genes with a combination;
  4. the regulators bound to a significant number of the promoters with a combination.
Then the same quantities for every combination the paper and its website print, whether or not our own
search finds it, so that each published number has a counterpart.

Variants rerun the analysis with one setting changed (sensitivity; never the result that is compared):
  noclip      upstream sequences not stopped at a neighbouring ORF
  clip_all    stopped at every ORF of the 2001 annotation
  bg_ge       background: ChIP p >= 0.8 instead of > 0.8
  const_log   constant-expression genes by the SD of log intensities instead of raw intensities
"""
import argparse
import bz2
import json
import math
import tarfile
from pathlib import Path

import numpy as np

import combireg
from combireg import core as C

import datasets as D

HISTONES = {"YDR225W": "HTA1", "YDR224C": "HTB1", "YBL003C": "HTA2", "YBL002W": "HTB2", "YBR010W": "HHT1",
            "YBR009C": "HHF1", "YNL031C": "HHT2", "YNL030W": "HHF2", "YPL127C": "HHO1"}
G1_SETTINGS = {"p_threshold": 2e-15, "min_promoters": 60, "tf_threshold": 1e-7}
OTHER_SETTINGS = {"p_threshold": 2e-5, "min_promoters": 8, "tf_threshold": 1e-2}
ONE_PROMOTER = "YNL339C"  # left out in a test of a cause (single.without_one_promoter)


def constant_genes(downloads, fraction=0.2, log=False):
    """Genes with a constant profile: the lowest fifth of the standard deviation over the 17 time points of
    Cho et al., taken over all 6,601 probes of the array."""
    with tarfile.open(next(Path(downloads).glob("som_*.tar.gz"))) as tar:
        raw = bz2.decompress(tar.extractfile("som/data/yeast.tab.bz2").read()).decode().strip().splitlines()[1:]
    names, sd = [], []
    for line in raw:
        f = line.split()
        v = np.array([float(x) for x in f[1:18]])
        names.append(f[0].strip('"').split("/")[0].upper())
        sd.append(np.log(np.clip(v, 20, None)).std() if log else v.std())
    cut = np.quantile(np.array(sd), fraction)
    return {n for n, s in zip(names, sd) if s <= cut}, len(names)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("downloads")
    ap.add_argument("published", help="folder with gene_sets.json and published_values.json")
    ap.add_argument("out")
    ap.add_argument("--variant", default="main", choices=["main", "noclip", "clip_all", "bg_ge", "const_log"])
    ap.add_argument("--no-published", action="store_true", help="skip the published combinations and the text statements")
    args = ap.parse_args()
    v = args.variant

    gs = D.gene_sets(args.published)
    universe = gs["ALL4339"]
    tfs, pv = D.chip_pvalues(args.downloads)
    chroms, orfs = D.genome(args.downloads, "R20-1-1_20010629")
    kept_2003 = set(D.genome(args.downloads, "R27-1-1_20031001")[1])
    if v == "noclip":
        up = D.upstream_sequences(chroms, orfs, universe, clip=False)
    elif v == "clip_all":
        up = D.upstream_sequences(chroms, orfs, universe)
    else:
        up = D.upstream_sequences(chroms, orfs, universe, clip_by=kept_2003)
    P = C.Promoters(up)
    lengths = [len(s) for s in up.values()]
    cho, times = D.cho_expression(args.downloads)
    const, n_probes = constant_genes(args.downloads, log=(v == "const_log"))
    background2 = sorted(const & set(gs["NCC"]))
    bound = D.bound_sets(tfs, pv, universe)

    out = {"variant": v, "package": {"name": "combireg", "version": combireg.__version__},
           "inputs": {"promoters": len(universe), "regulators": len(tfs),
                      "gene_sets": {k: len(g) for k, g in gs.items()},
                      "upstream": {"genes_without_sequence": sum(1 for n in lengths if n == 0),
                                   "full_length_600": sum(1 for n in lengths if n == 600),
                                   "mean_length": round(float(np.mean(lengths)), 3)},
                      "expression": {"probes": n_probes, "orfs": len(cho),
                                     "of_4339": sum(g in cho for g in universe), "time_points": len(times)},
                      "constant_background": len(background2)}}

    # ---- step 1
    def step1(P):
        """(pairs of a regulator and a gene set with motifs, number of pairs with enough targets and non-targets)."""
        pairs, eligible = [], 0
        for j, tf in enumerate(tfs):
            targets = {g for g in universe if pv[g][j] < 1e-2}
            if v == "bg_ge":
                non = [g for g in gs["NCC"] if pv[g][j] >= 0.8]
            else:
                non = [g for g in gs["NCC"] if pv[g][j] > 0.8]
            for ph in ["All"] + D.PHASES:
                fg = [g for g in gs[ph] if g in targets]
                if len(fg) < 10 or len(non) < 500:
                    continue
                eligible += 1
                ms = C.single_motifs(P, fg, non, gs["All"])
                if ms:
                    pairs.append({"tf": tf, "phase": ph, "foreground": len(fg), "background": len(non),
                                  "motifs": [{k: m[k] for k in ("motif", "a", "b", "c", "d", "chi2", "log10p", "sequences", "rank")} for m in ms]})
        return pairs, eligible

    pairs, eligible = step1(P)
    pool = {}
    for r in pairs:
        for m in r["motifs"]:
            pool.setdefault(C.canonical(m["motif"]), []).append([r["tf"], r["phase"]])
    out["single"] = {"eligible_pairs": eligible, "pairs": pairs,
                     "tfs_with_motifs": sorted({r["tf"] for r in pairs}), "pool": {m: pool[m] for m in sorted(pool)}}

    # ---- a test of a cause, never a result: step 1 again with one promoter left out. Step 1 counts occurrences,
    # not promoters, so a promoter that repeats a word many times can carry a regulator's whole list. The upstream
    # sequence of YNL339C (YRF1-6, at the left end of chromosome XIV) is the telomeric repeat.
    one = ONE_PROMOTER
    if up.get(one):
        without, _ = step1(C.Promoters({g: ("" if g == one else s) for g, s in up.items()}))
        left = {r["tf"] for r in without}
        lost = sorted({r["tf"] for r in pairs} - left)
        words = []
        for r in pairs:
            if r["tf"] in lost:
                for m in r["motifs"]:
                    k = len(m["motif"])
                    words.append({"tf": r["tf"], "phase": r["phase"], "motif": m["motif"], "a": m["a"],
                                  "in_the_promoter": int(P.occurrences([one], k)[C._code_of(C.canonical(m["motif"]))])})
        out["single"]["without_one_promoter"] = {
            "gene": one, "upstream_length": len(up[one]), "pairs": len(without), "tfs_with_motifs": sorted(left),
            "tfs_lost": lost, "tfs_gained": sorted(left - {r["tf"] for r in pairs}), "words_of_the_lost": words}

    # ---- every published motif of Web Table A (Table 1 is its first five columns), with our numbers
    if not args.no_published:
        pubv = json.load(open(Path(args.published) / "published_values.json"))
        ours = {(r["tf"], r["phase"]): {C.canonical(m["motif"]): m for m in r["motifs"]} for r in pairs}
        cells = []
        for r in pubv["web_table_a"]:
            j = tfs.index(r["tf"])
            fg = [g for g in gs[r["phase"]] if pv[g][j] < 1e-2]
            non = [g for g in gs["NCC"] if (pv[g][j] >= 0.8 if v == "bg_ge" else pv[g][j] > 0.8)]
            for k, (motif, exponent) in enumerate(r["motifs"]):
                w = C.word_test(P, motif, fg, non)
                mine = ours.get((r["tf"], r["phase"]), {})
                cells.append({"tf": r["tf"], "phase": r["phase"], "motif": motif, "position": k + 1, "published_exponent": exponent,
                              "a": w["a"], "c": w["c"], "log10p": w["log10p"], "in_our_list": w["motif"] in mine,
                              "sequences": int((P.has(motif) & P.mask(gs["All"])).sum())})
        out["single"]["published_cells"] = cells
        out["single"]["not_published"] = [{"tf": tf, "phase": ph, "motif": m, "log10p": d["log10p"]}
                                          for (tf, ph), ms in sorted(ours.items()) for m, d in ms.items()
                                          if m not in {C.canonical(x) for r in pubv["web_table_a"] if (r["tf"], r["phase"]) == (tf, ph) for x, _ in r["motifs"]}]

    # ---- helpers for steps 2-4
    def expr(genes):
        g = [x for x in genes if x in cho]
        return C.normalize_profiles(np.array([cho[x] for x in g]), ddof=0) if len(g) >= 2 else None

    phase_asd = {ph: C.asd_score(expr(gs[ph]), ddof=0) for ph in D.PHASES}
    out["phase_asd"] = phase_asd

    def describe(ph, motifs, tf_threshold):
        motifs = [C.canonical(m) for m in motifs]
        fg_genes = C.genes_with(P, motifs, gs[ph])
        r = C.combination_test(len(fg_genes), len(gs[ph]), len(C.genes_with(P, motifs, background2)), len(background2))
        z = expr(fg_genes)
        r["asd"] = C.asd_score(z, ddof=0) if z is not None else None
        r["coherent"] = r["asd"] is not None and r["asd"] < phase_asd[ph]
        r["genes"] = fg_genes
        r["tfs"] = [{"tf": t["tf"], "t": t["t"], "T": t["T"], "p": t["p"]} for t in
                    C.overrepresented_tfs(bound, universe, fg_genes, 1.0 + 1e-9)]
        r["over_tfs"] = [t["tf"] for t in r["tfs"] if t["p"] < tf_threshold]
        r["chip_tfs"] = {m: sorted({tf for tf, _ in pool.get(m, [])}) for m in motifs}
        r["motifs"] = motifs
        return r

    # ---- steps 2 to 4 on our own motif pool
    found = {}
    for ph in D.PHASES:
        st = G1_SETTINGS if ph == "G1" else OTHER_SETTINGS
        cs = C.combinations(P, sorted(pool), gs[ph], background2, p_threshold=st["p_threshold"],
                            min_promoters=st["min_promoters"], merge=False)
        merged = C.merge_combinations(cs, P, gs[ph])
        rows = []
        for c in merged:
            d = describe(ph, c["motifs"], st["tf_threshold"])
            d["tfs"] = [t for t in d["tfs"] if t["p"] < 1e-2]
            del d["genes"]
            rows.append(d)
        found[ph] = {"before_merging": len(cs), "after_merging": len(merged),
                     "coherent": sum(r["coherent"] for r in rows),
                     "combinations": sorted(rows, key=lambda r: (-r["chi2"], r["motifs"]))}
    out["combinations"] = found

    # ---- every published combination, with our numbers
    if not args.no_published:
        pub = json.load(open(Path(args.published) / "published_values.json"))
        in_list = {ph: {tuple(r["motifs"]): r for r in found[ph]["combinations"]} for ph in D.PHASES}
        before = {}
        for ph in D.PHASES:
            st = G1_SETTINGS if ph == "G1" else OTHER_SETTINGS
            before[ph] = {c["motifs"] for c in C.combinations(P, sorted(pool), gs[ph], background2, merge=False,
                                                              p_threshold=st["p_threshold"], min_promoters=st["min_promoters"])}

        def evaluate(ph, motifs):
            st = G1_SETTINGS if ph == "G1" else OTHER_SETTINGS
            d = describe(ph, motifs, st["tf_threshold"])
            key = tuple(sorted(d["motifs"]))
            d["all_in_pool"] = all(m in pool for m in d["motifs"])
            d["passes_thresholds"] = d["chi2"] > C._chi2_cut(st["p_threshold"]) and d["a"] >= st["min_promoters"]
            d["found_before_merging"] = key in before[ph]
            d["found"] = key in in_list[ph] and in_list[ph][key]["coherent"]
            return d

        out["table2"] = [dict(evaluate(r["phase"], v2), row=i, variant=j)
                         for i, r in enumerate(pub["table2"]) for j, v2 in enumerate(r["variants"])]
        out["spreadsheet"] = [dict(evaluate(r["phase"], r["motifs"]), row=i) for i, r in enumerate(pub["spreadsheet"])]
        for r in out["spreadsheet"]:
            r.pop("genes")
        out["targets"] = []
        for t in pub["targets"]:
            ours = set(C.genes_with(P, t["motifs"], gs[t["phase"]]))
            theirs = set(t["genes"]) & set(gs[t["phase"]])
            out["targets"].append({"page": t["page"], "phase": t["phase"], "motifs": t["motifs"],
                                   "published_in_phase_set": len(theirs), "published_outside_phase_set": len(set(t["genes"]) - theirs),
                                   "ours": len(ours), "both": len(ours & theirs),
                                   "published_only": sorted(theirs - ours), "ours_only": sorted(ours - theirs),
                                   # step 4 of our code on the archived list itself
                                   "tfs_from_published_list": [{"tf": x["tf"], "t": x["t"], "T": x["T"], "p": x["p"]} for x in
                                                               C.overrepresented_tfs(bound, universe, sorted(theirs), 1e-2)]})

        # ---- statements of the text
        text = {}
        g2m = describe("G2M", ["GTAAACA", "TTCCTAA"], 1e-2)
        ptf = {t["tf"]: t["p"] for t in g2m["tfs"]}
        text["fkh"] = {"promoters": g2m["a"], "FKH2": ptf.get("FKH2"), "FKH1": ptf.get("FKH1")}
        # the row "CGCGAA[A] and TAAACAA" of Table 2: the website's gene list for it has the longer word
        s = describe("S", ["CGCGAAA", "TAAACAA"], 1e-2)
        s_short = describe("S", ["CGCGAA", "TAAACAA"], 1e-2)
        hist = [g for g in s["genes"] if g in HISTONES]
        other = [g for g in s["genes"] if g not in HISTONES]

        def sub(genes):
            z = expr(genes)
            tf = C.overrepresented_tfs(bound, universe, genes, 1.0 + 1e-9)
            return {"genes": genes, "asd": C.asd_score(z, ddof=0) if z is not None else None,
                    "tfs": {t["tf"]: t["p"] for t in tf if t["p"] < 1e-2}}
        text["s_phase"] = {"all": {"genes": s["genes"], "asd": s["asd"]}, "histone": sub(hist), "other": sub(other)}
        text["s_phase_cgcgaa"] = {"all": {"genes": s_short["genes"], "asd": s_short["asd"]},
                                  "histone": sub([g for g in s_short["genes"] if g in HISTONES]),
                                  "other": sub([g for g in s_short["genes"] if g not in HISTONES])}
        hp = [g for g in universe if g in HISTONES]
        s_pub = sorted(set(next(t for t in pub["targets"] if t["phase"] == "S")["genes"]) & set(gs["S"]))
        text["s_phase_published_list"] = {"histone": sub([g for g in s_pub if g in HISTONES]),
                                          "other": sub([g for g in s_pub if g not in HISTONES])}
        text["histone_promoters"] = {"genes": hp, "tfs": {t["tf"]: t["p"] for t in C.overrepresented_tfs(bound, universe, hp, 1e-2)}}
        text["cgcgtc_tfs"] = sorted({tf for tf, _ in pool.get("CGCGTC", [])})
        # Mth1 (website): CAGCAG; CGCGTC with a lower demand on foreground occurrences; both in G1
        j = tfs.index("MTH1")
        fg = [g for g in gs["All"] if pv[g][j] < 1e-2]
        non = [g for g in gs["NCC"] if pv[g][j] > 0.8]
        loose = {m["motif"]: m for m in C.single_motifs(P, fg, non, gs["All"], top=0, min_occurrences=1, merge=False)}
        text["mth1"] = {"foreground": len(fg), "CAGCAG": loose.get("CAGCAG"), "CGCGTC": loose.get("CGCGTC"),
                        "G1_CAGCAG_CGCGTC": {k: describe("G1", ["CAGCAG", "CGCGTC"], 1e-2)[k] for k in ("a", "c", "chi2", "log10p")}}
        g1c = describe("G1", ["CGCGTC"], 1e-2)
        text["cgcgtc_g1"] = {"promoters": g1c["a"], "tfs": {t["tf"]: t["p"] for t in g1c["tfs"] if t["p"] < 1e-2}}
        out["text"] = text
        for r in out["table2"]:
            r.pop("genes")

    Path(args.out).write_text(json.dumps(out, indent=1) + "\n")
    print(f"{args.out}: {len(pairs)} TF-phase pairs with motifs, {len(out['single']['tfs_with_motifs'])} regulators, "
          f"{len(pool)} motifs; combinations kept " + ", ".join(f"{ph} {found[ph]['coherent']}" for ph in D.PHASES))


if __name__ == "__main__":
    main()
