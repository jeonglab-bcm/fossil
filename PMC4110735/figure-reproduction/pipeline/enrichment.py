"""Tables 3, 4 and 5: GeCON modules from the real datasets and their GO enrichment.

GeneMANIA's 2014 data and FuncAssociate are not available, so every module is tested with one local
method: a hypergeometric test of each GO term (annotations propagated up is_a and part_of; NOT annotations
dropped) against the dataset's annotated genes, Benjamini-Hochberg within the module. Table 4 printed
GeneMANIA's Q values and Table 5 FuncAssociate's p values; we compare in kind: is the paper's term enriched
(Q < 0.05) in one of our modules of the same dataset?

Our settings (the paper gives neither the filters nor how modules were cut from the network):
- genes standardised (mean 0, sd 1) before GeCON: on raw or log values all edge angles sit near 45 or 135
  degrees and GeCON connects every pair (see the README);
- tau 20, theta 0.8 (0.7 and 0.9 as a sensitivity check; at 0.7 the GDS sets form one giant component); a module is a connected component with at least 5 genes;
- gene filters: the first rows of GEO's table up to the paper's gene count (GDS3702 3000, GDS958 4000, GDS825
  277): the genes the paper names for GDS3702 and the labels legible in Fig. 6a all lie there. The most
  variable genes, the filter tried first, are run beside it (subset_sensitivity)
  (fig1_fig6.gds825_subset), a gene counted once however many of its probes are in a module;
- Arabidopsis: the 138 rows of the only file on the cited page carry a GenBank accession and a short name.
  A name is mapped to a TAIR locus when it is the symbol or a synonym of exactly one locus in GO's
  Arabidopsis annotation file; the other rows stay in GeCON's input and are left out of the enrichment test.
  The counts are in enrich.json (thaliana_mapping).

Beside the paper's terms, each row records our Q and p of the term, and the p the same module gets against
the whole annotated genome instead of the dataset's genes (the background GeneMANIA and FuncAssociate use),
a hypothesis test for the size of the paper's Q values.

Usage: enrichment.py DOWNLOADS PAPER_VALUES.json OUT.json
"""
import gzip, json, os, re, sys
from collections import defaultdict
import numpy as np
from scipy.stats import hypergeom
import gecon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fig1_fig6

TAU, THETA, MIN_MODULE = 20.0, 0.8, 5
THETAS = [0.7, 0.8, 0.9]  # sensitivity
# GDS3702 modules whose genes the paper's text names (Biological significance section)
PAPER_MODULES = {"GDS3702": {"2": "Dad1 BI281185 Eif4h Gnb1 Ahcy Dpyd Aldh3a1 Pex6".split(),
                             "3": "Eif4a3 Psmc2 Cat Pick1 Zranb2 Erap1 Sacm1l".split(),
                             "4": "AI411286 Mrps26 Pim3 Thra Uso1 Apcs Cacna1a Pfn2 Ptp4a2 Hrsp12".split()}}
NAME_FIXES = {  # the paper's spelling -> the GO term name it means
    "aging regulation of": "regulation of aging",
    "response to neutrient": "response to nutrient",
    "DNA-dependent DNA replication": "DNA replication",
    "folic acid and derivative biosynthetic process": "folic acid-containing compound biosynthetic process",
    "cell cycle phase": "cell cycle process",
    "intracellular part": "intracellular anatomical structure",
    "receptor binding": "signaling receptor binding",
    "protein complex": "protein-containing complex",
}


def read_obo(path):
    terms, cur = {}, None
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if line == "[Term]":
            cur = {"parents": set(), "syn": []}
        elif line.startswith("[") and line.endswith("]"):
            cur = None
        elif cur is not None:
            if line.startswith("id: "):
                cur["id"] = line[4:]
                terms[cur["id"]] = cur
            elif line.startswith("name: "):
                cur["name"] = line[6:]
            elif line.startswith("namespace: "):
                cur["ns"] = line[11:]
            elif line.startswith("is_a: "):
                cur["parents"].add(line[6:16])
            elif line.startswith("relationship: part_of "):
                cur["parents"].add(line[22:32])
            elif line.startswith("synonym: "):
                m = re.match(r'synonym: "(.*)" (EXACT|NARROW|BROAD|RELATED)', line)
                if m and m.group(2) == "EXACT":
                    cur["syn"].append(m.group(1))
            elif line.startswith("is_obsolete: true"):
                cur["obsolete"] = True
            elif line.startswith("alt_id: "):
                terms[line[8:]] = cur
    return terms


def ancestors(terms):
    memo = {}

    def up(t):
        if t in memo:
            return memo[t]
        s = {t}
        for p in terms.get(t, {}).get("parents", ()):
            s |= up(p)
        memo[t] = s
        return s

    return up


def read_gaf(path, key):
    """gene key (symbol, or a yeast systematic name from the synonyms) -> set of GO ids. For "arath" the key
    is every symbol or synonym that names exactly one locus (see the module docstring)."""
    if key == "arath":
        return read_gaf_names(path)[0]
    ann = defaultdict(set)
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith("!"):
                continue
            p = line.rstrip("\n").split("\t")
            if "NOT" in p[3]:
                continue
            names = {p[2].upper()}
            if key == "yeast":
                names |= {s.upper() for s in p[10].split("|") if re.match(r"^Y[A-P][LR]\d{3}[WC](-[A-Z])?$", s.upper())}
            for n in names:
                ann[n].add(p[4])
    return ann


def gaf_objects(path):
    """annotated gene (the file's object id) -> set of GO ids: the whole annotated genome."""
    obj = defaultdict(set)
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if not line.startswith("!"):
                p = line.split("\t", 5)
                if "NOT" not in p[3]:
                    obj[p[1]].add(p[4])
    return obj


def read_gaf_names(path):
    """Arabidopsis: name (symbol or synonym, upper case) -> GO ids of its locus, for names of exactly one
    locus; also the names that belong to several loci."""
    loci, names = defaultdict(set), defaultdict(set)
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith("!"):
                continue
            p = line.rstrip("\n").split("\t")
            for n in {p[2].upper()} | {s.upper() for s in p[10].split("|") if s}:
                names[n].add(p[1])
            if "NOT" not in p[3]:
                loci[p[1]].add(p[4])
    ann = {n: loci[next(iter(l))] for n, l in names.items() if len(l) == 1 and loci[next(iter(l))]}
    return ann, {n for n, l in names.items() if len(l) > 1}


def bh(p):
    p = np.asarray(p)
    n = len(p)
    o = np.argsort(p)
    q = np.empty(n)
    q[o] = np.minimum.accumulate((p[o] * n / np.arange(1, n + 1))[::-1])[::-1]
    return np.minimum(q, 1)


def gds_matrix(path):
    probes, sym, vals, inside = [], [], [], False
    with gzip.open(path, "rt", encoding="latin-1") as f:
        for line in f:
            if line.startswith("!dataset_table_begin"):
                inside = True
                next(f)
                continue
            if line.startswith("!dataset_table_end"):
                break
            if inside:
                p = line.rstrip("\n").split("\t")
                try:
                    v = [float(x) for x in p[2:]]
                except ValueError:
                    continue
                probes.append(p[0])
                sym.append(p[1])
                vals.append(v)
    return probes, sym, np.array(vals)


def top_variable(sym, X, n, log=True):
    L = np.log2(np.maximum(X, 1.0)) if log else X
    sd = L.std(1)
    order = np.argsort(-sd, kind="mergesort")
    keep, seen = [], set()
    for i in order:
        s = sym[i].upper()
        if s in seen or not s or s.startswith("---") or sd[i] == 0:
            continue
        seen.add(s)
        keep.append(i)
        if len(keep) == n:
            break
    return [sym[i].upper() for i in keep], L[keep]


def first_rows(probes, sym, X, n, log=True):
    """The first n rows of GEO's table that hold a value in every sample (a row without a symbol keeps its probe id).

    The paper gives only the gene counts. Every gene it names for GDS3702 that the file holds (22 of 25) is among
    the first 1000 of the file's 31099 rows, and every legible label of Fig. 6a among the first 277 of GDS825.
    """
    L = np.log2(np.maximum(X[:n], 1.0)) if log else X[:n]
    return [(s or p).upper() for p, s in zip(probes[:n], sym[:n])], L


def datasets(downloads, subset="first"):
    out = {}
    rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(downloads, "normcho_237_4class.txt"))][1:]
    rows = [r for r in rows if len(r) > 18]
    out["Yeast KY"] = ([r[0].upper() for r in rows], np.array([[float(v) for v in r[2:19]] for r in rows]), "yeast",
                       "normcho_237_4class.txt (the site's normalised variant), 237 genes x 17 conditions")
    how = "first rows of the file" if subset == "first" else "most variable genes"
    probes, sym, X = gds_matrix(os.path.join(downloads, "GDS3702.soft.gz"))
    g, L = first_rows(probes, sym, X, 3000) if subset == "first" else top_variable(sym, X, 3000)
    out["GDS3702"] = (g, L, "rat", f"GDS3702 log2 counts, the 3000 {how}, 12 samples")
    probes, sym, X = gds_matrix(os.path.join(downloads, "GDS958.soft.gz"))
    g, L = first_rows(probes, sym, X, 4000) if subset == "first" else top_variable(sym, X, 4000)
    out["GDS958"] = (g, L, "mouse", f"GDS958 log2 counts, the 4000 {how}, 12 samples")
    if subset != "first":
        sym, G = fig1_fig6.gds825_most_variable(os.path.join(downloads, "GDS825.soft.gz"))
        out["GDS825"] = (sym, G, "human", f"GDS825 values, the {len(sym)} most variable probes, {G.shape[1]} samples")
        return out
    so, S, _ = fig1_fig6.sporulation(os.path.join(downloads, "spospread.txt"))
    out["Sporulation"] = (so, S, "yeast", f"spospread.txt, log2 red/green of the seven time points, the {len(so)} genes whose root mean square exceeds {fig1_fig6.SPO_RMS}")
    sym, G = fig1_fig6.gds825_subset(os.path.join(downloads, "GDS825.soft.gz"))
    out["GDS825"] = (sym, G, "human", f"GDS825 values, the first {len(sym)} rows of the file (the set of Fig. 6a; {len(set(sym))} gene symbols), {G.shape[1]} samples")
    gc, _, C = fig1_fig6.kayee(os.path.join(downloads, "raw_cellcycle_384_17.txt"))
    out["Yeast cell cycle"] = (gc, C, "yeast", f"raw_cellcycle_384_17.txt, {len(gc)} genes x {C.shape[1]} conditions")
    tg, T = fig1_fig6.thaliana(os.path.join(downloads, "ClusterData.txt"))
    out["Thaliana"] = (tg, T, "arath", f"ClusterData.txt, {len(tg)} genes x {T.shape[1]} conditions, names mapped to TAIR loci through GO's annotation file")
    return out


def paper_rule(downloads):
    """The gene lists the paper prints for GDS3702, against two readings of its connection rule on the file's own values.

    (1) Up/down sequences: how many named genes of a module share one sequence of the 11 steps, or its mirror image.
    (2) Eq. (10) alone: a pair is connected when one support by itself exceeds theta (here 0.95: all 11 steps), values
    not standardised, tau 20; how many named genes then share one module.
    """
    probes, sym, X = gds_matrix(os.path.join(downloads, "GDS3702.soft.gz"))
    names = [(s or p).upper() for p, s in zip(probes, sym)]
    first = {}
    for i, g in enumerate(names):
        first.setdefault(g, i)
    out = {"rows_in_file": len(names), "modules": {}}
    cls = fig1_fig6.sequence_class(X[:3000])
    size = {}
    for c in cls:
        size[c] = size.get(c, 0) + 1
    out["sequences_among_first_3000_rows"] = len(size)
    out["chance_two_rows_share_a_sequence"] = float(f"{sum(v * (v - 1) for v in size.values()) / (3000 * 2999):.3g}")
    A = fig1_fig6.single_support_network(gecon.supports(X[:3000], tau=TAU), 0.95)
    mods = gecon.modules(A, 2)
    where = {i: k for k, m in enumerate(mods) for i in m}
    out["single_support"] = {"theta": 0.95, "tau": TAU, "rows": 3000, "modules": len(mods), "largest": [len(m) for m in mods[:5]]}
    last = 0
    for name, lst in PAPER_MODULES["GDS3702"].items():
        idx = [first[g.upper()] for g in lst if g.upper() in first]
        last = max([last] + idx)
        idx = [i for i in idx if i < 3000]
        cs = [cls[i] for i in idx]
        top = max(set(cs), key=cs.count)
        ms = [where[i] for i in idx if i in where]
        best = max(set(ms), key=ms.count) if ms else None
        out["modules"][name] = {"genes_named": len(lst), "in_file": len(idx), "rows": [i + 1 for i in idx],
                                "sharing_one_sequence_or_its_mirror": cs.count(top), "rows_with_that_sequence_among_first_3000": size[top],
                                "rows_with_that_sequence_among_first_1000": int(sum(c == top for c in cls[:1000])),
                                "together_by_single_support": ms.count(best) if ms else 0,
                                "size_of_that_module": len(mods[best]) if ms else 0}
    out["last_row_of_a_named_gene"] = last + 1
    return out


def analyse(data, theta, terms, up, gafs, downloads, gaf_cache, genome, single=False, standardise=True):
    res = {"datasets": {}}
    for ds, (genes, X, org, desc) in data.items():
        if org not in gaf_cache:
            gaf_cache[org] = read_gaf(os.path.join(downloads, gafs[org]), org)
        ann_raw = gaf_cache[org]
        Z = fig1_fig6.zscore(X) if standardise else X  # a row without variance (one Arabidopsis row) stays at zero
        A, sup = gecon.gecon(Z, theta=theta, tau=TAU)
        if single:  # Eq. (10) alone: one support above theta
            A = fig1_fig6.single_support_network(sup, theta)
        mods = gecon.modules(A, MIN_MODULE)
        ann = {}
        for g in genes:
            s = set()
            for t in ann_raw.get(g, ()):
                s |= up(t)
            if s:
                ann[g] = s
        universe = sorted({g for g in genes if g in ann})  # a gene once, however many probes it has
        counts = defaultdict(int)
        for g in universe:
            for t in ann[g]:
                counts[t] += 1
        N = len(universe)
        if org not in genome:  # the whole annotated genome: every annotated gene of the annotation file, propagated
            gc = defaultdict(int)
            objects = gaf_objects(os.path.join(downloads, gafs[org]))
            for ts in objects.values():
                s = set()
                for t in ts:
                    s |= up(t)
                for t in s:
                    gc[t] += 1
            genome[org] = (len(objects), gc)
        GN, gcounts = genome[org]
        mres = []
        for k, m in enumerate(mods):
            mg = sorted({genes[i] for i in m if genes[i] in ann})
            mc = defaultdict(int)
            for g in mg:
                for t in ann[g]:
                    mc[t] += 1
            tids = [t for t, c in mc.items() if c >= 2 and t in terms and terms[t].get("ns") and t not in (
                "GO:0008150", "GO:0003674", "GO:0005575")]
            p = [hypergeom.sf(mc[t] - 1, N, counts[t], len(mg)) for t in tids]
            q = bh(p) if p else []
            hits = sorted(zip(q, p, tids), key=lambda x: (x[0], x[1], x[2]))  # ties by GO id, not set order
            mres.append({"module": k + 1, "genes": len(m), "annotated": len(mg),
                         "top": [{"go": t, "name": terms[t]["name"], "q": float(f"{qq:.3g}"), "p": float(f"{pp:.3g}"),
                                  "in_module": mc[t], "in_dataset": counts[t]} for qq, pp, t in hits[:5]],
                         "significant": {t: float(f"{qq:.3g}") for qq, pp, t in hits if qq < 0.05},
                         "p": {t: float(f"{pp:.3g}") for qq, pp, t in hits if qq < 0.05},
                         "p_genome_background": {t: float(f"{hypergeom.sf(mc[t] - 1, GN, gcounts[t], len(mg)):.3g}") for qq, pp, t in hits if qq < 0.05},
                         "counts": {t: [mc[t], counts[t]] for qq, pp, t in hits if qq < 0.05}})
        res["datasets"][ds] = {"source": desc, "genes": len(genes), "conditions": int(X.shape[1]), "annotated": N,
                               "edges": int(np.triu(A != 0, 1).sum()), "negative_edges": int(np.triu(A == -1, 1).sum()),
                               "modules": mres}
        if ds in PAPER_MODULES:  # the gene lists the paper prints: are they together in a module of ours?
            where = {genes[i]: k + 1 for k, m in enumerate(mods) for i in m}
            idx = {g: i for i, g in enumerate(genes)}
            pm = {}
            for name, lst in PAPER_MODULES[ds].items():
                have = [g.upper() for g in lst if g.upper() in idx]
                inmod = [where[g] for g in have if g in where]
                pairs = [(a, b) for i, a in enumerate(have) for b in have[i + 1:]]
                pm[name] = {"genes_named": len(lst), "in_our_genes": len(have), "in_a_module_of_ours": len(inmod),
                            "most_in_one_module": max((inmod.count(x) for x in set(inmod)), default=0),
                            "pairs": len(pairs), "pairs_connected": int(sum(A[idx[a], idx[b]] != 0 for a, b in pairs))}
            res["datasets"][ds]["paper_modules"] = pm
        print(ds, len(genes), "edges", res["datasets"][ds]["edges"], "modules", [m["genes"] for m in mres][:10], flush=True)
    return res


def paper_rows(res, pv, terms, by_name):
    out = {}
    # the paper's rows: is the term enriched in one of our modules of that dataset?
    for tab in ("table4", "table5"):
        rows = []
        for row in pv[tab]:
            ds, mod, name = row[0], row[1], row[2]
            fixed = NAME_FIXES.get(name, name)
            tid = by_name.get(fixed.lower())
            entry = {"dataset": ds, "module": mod, "term": name, "go": tid, "go_name": terms[tid]["name"] if tid else None}
            if ds not in res["datasets"]:
                entry["found"] = None
            else:
                best = None
                for m in res["datasets"][ds]["modules"]:
                    q = m["significant"].get(tid)
                    if q is not None and (best is None or q < best[1]):
                        best = (m["module"], q)
                entry["found"] = "yes" if best else "no"
                entry["our_module"], entry["our_q"] = (best if best else (None, None))
                if best:
                    mm = res["datasets"][ds]["modules"][best[0] - 1]
                    entry["our_p"], entry["our_p_genome_background"] = mm["p"][tid], mm["p_genome_background"][tid]
                    entry["our_module_genes"], entry["term_genes_in_module"], entry["term_genes_in_dataset"] = mm["annotated"], mm["counts"][tid][0], mm["counts"][tid][1]
            entry["paper_value"] = row[3]
            rows.append(entry)
        out[tab] = rows
    return out


def main():
    downloads, paper, outp = sys.argv[1:4]
    pv = json.load(open(paper))
    terms = read_obo(os.path.join(downloads, "go-basic.obo"))
    up = ancestors(terms)
    by_name = {}
    for t in terms.values():
        if t.get("obsolete") or "name" not in t:
            continue
        by_name.setdefault(t["name"].lower(), t["id"])
        for s in t["syn"]:
            by_name.setdefault(s.lower(), t["id"])
    gafs = {"yeast": "YEAST-mod.gaf.gz", "rat": "RAT-mod.gaf.gz", "mouse": "MOUSE-mod.gaf.gz", "human": "HUMAN-uniprot.gaf.gz", "arath": "ARATH-mod.gaf.gz"}
    res = {"settings": {"tau": TAU, "theta": THETA, "min_module": MIN_MODULE, "standardise": True,
                        "test": "hypergeometric, BH within module, GO propagated over is_a and part_of",
                        "go_release": "2026-08-05"}, "datasets": {}}
    data = datasets(downloads)
    gaf_cache, genome = {}, {}
    sens = {}
    largest = {}
    enriched, sens_q, paper_mods = {}, {}, {}
    for th in THETAS:
        r_th = analyse(data, th, terms, up, gafs, downloads, gaf_cache, genome)
        rows_th = paper_rows(r_th, pv, terms, by_name)
        sens[f"{th:g}"] = {tab: sum(x["found"] == "yes" for x in rows_th[tab]) for tab in rows_th}
        sens_q[f"{th:g}"] = {tab: [x.get("our_q") for x in rows_th[tab]] for tab in rows_th}
        paper_mods[f"{th:g}"] = {d: v["paper_modules"] for d, v in r_th["datasets"].items() if "paper_modules" in v}
        enriched[f"{th:g}"] = {d: [sum(bool(m["significant"]) for m in v["modules"]), len(v["modules"])] for d, v in r_th["datasets"].items()}
        largest[f"{th:g}"] = {d: max([m["genes"] for m in v["modules"]], default=0) for d, v in r_th["datasets"].items()}
        if th == THETA:
            res["datasets"] = r_th["datasets"]
            res.update(rows_th)
    res["theta_sensitivity_found"] = sens
    res["theta_largest_module"] = largest
    res["theta_sensitivity_q"] = sens_q  # our Q of each row of the two tables at each theta (null: not found)
    res["theta_paper_modules"] = paper_mods
    res["theta_modules_enriched"] = enriched  # per dataset: [modules with a term at Q < 0.05, modules]
    # The gene subset and the connection rule, each changed alone at the main theta, to show what the tables owe to them.
    count = lambda r_: {tab: {d: f"{sum(x['found'] == 'yes' for x in rows if x['dataset'] == d)} of {sum(x['dataset'] == d for x in rows)}"
                              for d in dict.fromkeys(x["dataset"] for x in rows) if d in r_["datasets"]}
                        for tab, rows in paper_rows(r_, pv, terms, by_name).items()}
    total = lambda r_: {tab: sum(x["found"] == "yes" for x in rows) for tab, rows in paper_rows(r_, pv, terms, by_name).items()}
    res["found_by_dataset"] = count(res)
    alt = analyse(datasets(downloads, "variable"), THETA, terms, up, gafs, downloads, gaf_cache, genome)
    res["subset_sensitivity"] = {"what": "GDS3702, GDS958 and GDS825 cut to the most variable genes instead of the first rows of the file",
                                 "found": count(alt), "modules_enriched": {d: [sum(bool(m["significant"]) for m in v["modules"]), len(v["modules"])] for d, v in alt["datasets"].items()},
                                 "paper_modules": alt["datasets"]["GDS3702"]["paper_modules"]}
    res["rule_sensitivity"] = {}
    for name, kw in (("Eq. (10) alone (one support above theta), standardised values", {"single": True}),
                     ("Eq. (10) alone (one support above theta), values not standardised", {"single": True, "standardise": False})):
        r_ = analyse(data, THETA, terms, up, gafs, downloads, gaf_cache, genome, **kw)
        res["rule_sensitivity"][name] = {"found": total(r_), "found_by_dataset": count(r_),
                                         "modules_enriched": {d: [sum(bool(m["significant"]) for m in v["modules"]), len(v["modules"])] for d, v in r_["datasets"].items()},
                                         "largest_module": {d: max([m["genes"] for m in v["modules"]], default=0) for d, v in r_["datasets"].items()},
                                         "paper_modules": r_["datasets"]["GDS3702"]["paper_modules"]}
    res["paper_rule"] = {"GDS3702": paper_rule(downloads)}
    tg = data["Thaliana"][0]
    amb = read_gaf_names(os.path.join(downloads, gafs["arath"]))[1]
    res["thaliana_mapping"] = {"rows": len(tg), "mapped_to_one_locus": sum(g in gaf_cache["arath"] for g in tg),
                               "name_of_several_loci": sum(g in amb and g not in gaf_cache["arath"] for g in tg),
                               "name_not_in_annotation_file": sum(g not in amb and g not in gaf_cache["arath"] for g in tg),
                               "mapped": sorted(g for g in tg if g in gaf_cache["arath"])}
    for tab in ("table4", "table5"):
        print(tab, [(r["dataset"], r["term"][:25], r["found"], r.get("our_q")) for r in res[tab]])
    print("found per theta", sens)
    json.dump(res, open(outp, "w"), indent=1)


if __name__ == "__main__":
    main()
