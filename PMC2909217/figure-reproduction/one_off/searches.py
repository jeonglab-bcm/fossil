"""One-off searches behind the open causes (not part of the pipeline; they need hosts that rate-limit).

    PYTHONPATH=../package/src:pipeline python one_off/searches.py INPUTS FEATURES.npz WORK_DIR OUT.json [PARTS]

INPUTS and FEATURES.npz are the PREPARE and FEATURES outputs of a pipeline run. WORK_DIR caches the
downloads. Writes output/searches.json, which results_notes.json quotes:

  wayback    the Wayback Machine's index (CDX) for the authors' site, home.ustc.edu.cn/~yzh33108
  biogrid    BioGRID's own archived releases 2.0.17 to 2.0.58 (downloads.thebiogrid.org): the Tong 2004
             rows, and every set of one to three experiment types scored on both of the paper's
             counts, 12,990 interactions among 4,478 proteins (ppi_subsets.py)
  biogrid_2_0_25_network   the closest release and filter as the PPI part of our network: the classifiers
             on the first repeat's pairs at 50% unlabelled, and the SGI pairs' binary medians
  sgd_copy   the same search on the pipeline's own input, SGD's copy of 2009-12-19 (set SGD_INTERACTIONS
             to interaction_data.tab.20091219.gz; not in the default PARTS)
  sgi_candidates   the synthetic-lethal pairs BioGRID 2.0.25 holds, from Tong 2004 and from all papers

PARTS is a comma list of the above (default: all); the other entries of OUT.json are kept.
eisen_expression.py adds the entry "eisen_expression".
"""
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "pipeline"))
import ppi_subsets  # noqa: E402

RELEASES = [f"2.0.{k}" for k in (17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 38, 47, 58)]
AGENT = {"User-Agent": "Mozilla/5.0 (reproduction check)"}


def get(url, tries=6, wait=75):
    for _ in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=300).read()
        except Exception as e:  # 429 from both hosts when asked too fast
            err = e
            time.sleep(wait)
    raise err


def wayback():
    rows = json.loads(get("https://web.archive.org/cdx/search/cdx?url=home.ustc.edu.cn/~yzh33108*&output=json&limit=500"))
    caps = [dict(zip(rows[0], r)) for r in rows[1:]]
    page = [c for c in caps if c["original"].lower().endswith("geneticinterpred.htm")]
    ok = sorted({c["original"].split("~yzh33108")[-1] or "/" for c in caps if c["statuscode"] == "200"})
    return {"query": "https://web.archive.org/cdx/search/cdx?url=home.ustc.edu.cn/~yzh33108*",
            "captures": len(caps), "captures_with_status_200": ok,
            "years_with_status_200": sorted({c["timestamp"][:4] for c in caps if c["statuscode"] == "200"}),
            "GeneticInterPred.htm": [{"timestamp": c["timestamp"], "status": c["statuscode"]} for c in page]}


def biogrid(work):
    out = {}
    for v in RELEASES:
        z = work / f"o-{v}.zip"
        if not z.exists() or z.stat().st_size < 100000:
            z.write_bytes(get(f"https://downloads.thebiogrid.org/Download/BioGRID/Release-Archive/BIOGRID-{v}/BIOGRID-ORGANISM-{v}.tab.zip"))
            time.sleep(75)
        a = ppi_subsets.analyse(ppi_subsets.rows_biogrid(str(z)))
        out[v] = {"tong_query_genes": a["tong_queries_A"], "tong_pairs": a["tong_pairs"], "subsets_tried": a["subsets_tried"],
                  "best": a["best"][0], "two_hybrid_and_affinity_capture_western": a["ours"]}
    return out


def release_network(inputs, features, work, version="2.0.25", systems=("Affinity Capture-Western", "Co-fractionation", "Two-hybrid")):
    import hypotheses as H
    from fgnssl import fgn
    ind = Path(inputs)
    d = np.load(features)
    genes = ind.joinpath("genes.txt").read_text().split()
    index = {g: i for i, g in enumerate(genes)}
    X = np.load(ind / "expression.npy")
    ppi = {tuple(sorted((a, b))) for a, b, s, _, _ in ppi_subsets.rows_biogrid(str(work / f"o-{version}.zip"))
           if s in systems and a != b}
    for a, b in ppi:
        for g in (a, b):
            if g not in index:
                index[g] = len(genes)
                genes.append(g)
    Xe = np.vstack([X, np.repeat(X.mean(0, keepdims=True), len(genes) - X.shape[0], axis=0)])
    cpx = np.loadtxt(ind / "complex_edges.tsv", dtype=np.int64, ndmin=2)
    E = np.unique(np.sort(np.vstack([np.array([(index[a], index[b]) for a, b in ppi]), cpx]), axis=1), axis=0)
    _, _, y, idx, lab, pairs = H._setup(inputs, features)
    w = fgn.edge_weights(Xe, fgn.dcca(Xe), E)
    res = H.evaluate(H.network_features(len(genes), E, w, pairs), lab, 0)
    import igraph as ig
    g = ig.Graph(n=len(genes), edges=E.tolist())
    m = len(np.unique(E))
    allp, yy = d["pairs"], d["y"]
    a, b = allp[yy == 1, 0], allp[yy == 1, 1]
    deg = np.array(g.degree()) / (m - 1)
    cc = np.nan_to_num(np.array(g.transitivity_local_undirected(mode="zero"), dtype=float))
    return {"release": version, "ppi_filter": " + ".join(systems), "ppi_interactions": len(ppi),
            "ppi_proteins": len({x for e in ppi for x in e}), "network_interactions": int(len(E)), "network_genes": int(m),
            "ssl": res["ssl"], "svm": res["svm"],
            "sgi_median_avg_degree": float(f"{np.median((deg[a] + deg[b]) / 2):.4g}"),
            "sgi_median_avg_clustering": float(f"{np.median((cc[a] + cc[b]) / 2):.4g}")}


def sgi_candidates(work, version="2.0.25"):
    """How many SGI pairs a release holds: Table 1's P-values imply more pairs than Tong 2004 has."""
    rows = [r for r in ppi_subsets.rows_biogrid(str(work / f"o-{version}.zip")) if r[0] != r[1]]
    out = {"release": version}
    for label, systems in (("synthetic_lethality", {"Synthetic Lethality"}),
                           ("synthetic_lethality_and_growth_defect", {"Synthetic Lethality", "Synthetic Growth Defect"})):
        out[label] = {"pairs_all_papers": len({tuple(sorted(r[:2])) for r in rows if r[2] in systems}),
                      "pairs_tong_2004": len({tuple(sorted(r[:2])) for r in rows if r[2] in systems and r[4] == "14764870"})}
    return out


if __name__ == "__main__":
    inputs, features, work, out = sys.argv[1:5]
    only = sys.argv[5].split(",") if len(sys.argv) > 5 else ["wayback", "biogrid", "biogrid_2_0_25_network", "sgi_candidates"]
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    rec = json.loads(Path(out).read_text()) if Path(out).exists() else {}
    rec["_note"] = "One-off searches (one_off/searches.py and eisen_expression.py), not rerun by the pipeline."
    rec["date"] = time.strftime("%Y-%m-%d")
    if "wayback" in only:
        try:
            rec["wayback"] = wayback()
        except Exception as e:
            rec.setdefault("wayback", {"error": re.sub(r"\s+", " ", str(e))[:200]})
    if "biogrid" in only:
        rec["biogrid"] = biogrid(work)
    if "biogrid_2_0_25_network" in only:
        rec["biogrid_2_0_25_network"] = release_network(inputs, features, work)
    if "sgd_copy" in only:  # SGD_INTERACTIONS=.../interaction_data.tab.20091219.gz, the pipeline's own input
        import os
        a = ppi_subsets.analyse(ppi_subsets.rows_sgd(os.environ["SGD_INTERACTIONS"]))
        rec["sgd_copy_2009_12_19"] = {"subsets_tried": a["subsets_tried"], "best": a["best"][0],
                                      "two_hybrid_and_affinity_capture_western": a["ours"], "two_hybrid": a["two_hybrid"]}
    if "sgi_candidates" in only:
        rec["sgi_candidates"] = sgi_candidates(work)
    Path(out).write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps({k: v for k, v in rec.items() if k != "biogrid"}, indent=1)[:4000])
