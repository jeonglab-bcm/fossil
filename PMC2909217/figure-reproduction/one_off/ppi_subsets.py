"""One-off: which experiment-type subsets of a BioGRID yeast table give the paper's PPI counts
(12,990 interactions among 4,478 proteins)? Scored on both counts. Also the Tong 2004 rows."""
import gzip, itertools, json, sys, collections, zipfile, io
def rows_sgd(path):
    for l in gzip.open(path, "rt", encoding="latin-1"):
        r = l.rstrip("\n").split("\t")
        pm = next((x[5:] for x in r[10].split("|") if x.startswith("PMID:")), "")
        yield r[0], r[2], r[4], ("genetic" if r[5].startswith("genetic") else "physical"), pm
def rows_biogrid(path):
    z = zipfile.ZipFile(path)
    name = next(n for n in z.namelist() if "cerevisiae" in n.lower())
    f = io.TextIOWrapper(z.open(name), encoding="latin-1")
    started = False
    for l in f:
        r = l.rstrip("\n").split("\t")
        if not started:
            started = r[0] == "INTERACTOR_A"
            continue
        if len(r) < 11 or r[9] != "4932" or r[10] != "4932":
            continue
        yield r[0], r[1], r[6], None, r[8]
GEN = {"Synthetic Lethality", "Synthetic Growth Defect", "Synthetic Rescue", "Dosage Rescue", "Dosage Lethality",
       "Dosage Growth Defect", "Phenotypic Enhancement", "Phenotypic Suppression", "Epistatic MiniArray Profile",
       "Negative Genetic", "Positive Genetic", "Synthetic Haploinsufficiency"}
def analyse(rows):
    by = collections.defaultdict(set); tong = []; exp_pm = collections.defaultdict(set)
    for a, b, sysm, kind, pm in rows:
        if a == b: continue
        gen = (kind == "genetic") if kind else (sysm in GEN)
        if pm == "14764870" and gen: tong.append((a, b, sysm))
        if not gen:
            by[sysm].add(tuple(sorted((a, b))))
            if pm not in ("11805826", "11805837"): by[sysm + " (not Gavin/Ho)"].add(tuple(sorted((a, b))))
    out = {"tong_rows": len(tong), "tong_queries_A": len({t[0] for t in tong}), "tong_genes_B": len({t[1] for t in tong}),
           "tong_pairs": len({tuple(sorted(t[:2])) for t in tong}), "tong_systems": dict(collections.Counter(t[2] for t in tong))}
    systems = sorted(k for k in by if "(" not in k)
    res = []
    def add(name, edges):
        n, p = len(edges), len({g for e in edges for g in e})
        res.append({"subset": name, "interactions": n, "proteins": p, "score": round(abs(n - 12990) / 12990 + abs(p - 4478) / 4478, 4)})
    for k in range(1, 4):
        for combo in itertools.combinations(systems, k):
            add(" + ".join(combo), set().union(*(by[c] for c in combo)))
    allp = set().union(*(by[s] for s in systems)); add("all physical", allp)
    add("all physical, not Gavin/Ho", set().union(*(by[s + " (not Gavin/Ho)"] for s in systems if s + " (not Gavin/Ho)" in by)))
    for s in systems: add("all physical except " + s, set().union(*(by[t] for t in systems if t != s)))
    res.sort(key=lambda r: r["score"])
    out["subsets_tried"] = len(res); out["best"] = res[:8]
    out["ours"] = next(r for r in res if r["subset"] == "Affinity Capture-Western + Two-hybrid")
    out["two_hybrid"] = next(r for r in res if r["subset"] == "Two-hybrid")
    return out
if __name__ == "__main__":
    p = sys.argv[1]
    print(json.dumps(analyse(rows_sgd(p) if p.endswith(".gz") else rows_biogrid(p)), indent=1))
