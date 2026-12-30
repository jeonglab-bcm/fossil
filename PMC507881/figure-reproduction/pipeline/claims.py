"""Test the paper's conclusions on our run.

Usage: claims.py ANALYSIS_JSON COMPARISON_JSON OUT_JSON

Each claim gets a test that our code computes from our own motif lists, combinations and over-represented TFs
(never from the paper's numbers), and a result: holds, partly or fails. The texts, places and items of the
claims are in results_notes.json; this step adds `test_detail` and `result`.
"""
import json
import sys
from pathlib import Path

from combireg import core as C

an = json.load(open(sys.argv[1]))
cmp_ = json.load(open(sys.argv[2]))
S, T = an["single"], an["text"]
pool = {m: {tf for tf, _ in v} for m, v in S["pool"].items()}
kept = {ph: [c for c in v["combinations"] if c["coherent"]] for ph, v in an["combinations"].items()}


def tfs_of(motif):
    return pool.get(C.canonical(motif), set())


def kept_with(ph, motifs, tfs):
    """A kept combination of the phase with exactly these motifs whose over-represented TFs include `tfs`."""
    want = sorted(C.canonical(m) for m in motifs)
    return any(sorted(c["motifs"]) == want and set(tfs) <= set(c["over_tfs"]) for c in kept[ph])


def result(parts):
    n = sum(bool(ok) for _, ok in parts)
    return "holds" if n == len(parts) else ("partly" if n else "fails")


def detail(parts):
    return "; ".join(f"{name}: {'yes' if ok else 'no'}" for name, ok in parts)


claims = {}

# c1: the motifs found from ChIP targets are the known motifs of the factors
known = [("FKH1", "GTAAACA"), ("FKH2", "GTAAACA"), ("MCM1", "TTCCTAA"), ("MBP1", "ACGCGT"), ("SWI4", "CGCGAAA"),
         ("SWI5", "CCAGCA"), ("ACE2", "CCAGCA"), ("STE12", "TGAAACA"), ("REB1", "CGGGTAA"), ("MET4", "CACGTGA")]
parts = []
for tf, core in known:
    mine = {m["motif"] for r in S["pairs"] if r["tf"] == tf for m in r["motifs"]}
    hit = any(C.canonical(core) in {C.canonical(m[i:i + len(core)]) for i in range(len(m) - len(core) + 1)} | {C.canonical(m)}
              or C.canonical(m) in {C.canonical(core[i:i + len(m)]) for i in range(len(core) - len(m) + 1)} for m in mine)
    parts.append((f"{tf.capitalize()} has a motif containing or contained in {core}", hit))
claims["c1"] = {"parts": parts}

# c2: Swi6 shares the motifs of Swi4 and Mbp1; Ndd1 that of Fkh2 (piggy-back binding)
parts = [("ACGCGT is in the lists of Mbp1 and Swi6", {"MBP1", "SWI6"} <= tfs_of("ACGCGT")),
         ("CGCGAA is in the lists of Swi4 and Swi6", {"SWI4", "SWI6"} <= tfs_of("CGCGAA")),
         ("GTAAACA is in the lists of Fkh2 and Ndd1", {"FKH2", "NDD1"} <= tfs_of("GTAAACA"))]
claims["c2"] = {"parts": parts}

# c3: G1
parts = [("ACGCGT is kept in G1 with Mbp1 and Swi6 over-represented", kept_with("G1", ["ACGCGT"], ["MBP1", "SWI6"])),
         ("ACGCGA and CGCGAA is kept in G1 with Swi4, Mbp1 and Stb1 over-represented", kept_with("G1", ["ACGCGA", "CGCGAA"], ["SWI4", "MBP1", "STB1"]))]
claims["c3"] = {"parts": parts}

# c4: S
s_ok = any(kept_with("S", m, ["SWI4", "SWI6", "FKH2", "HIR1"]) for m in (["CGCGAA", "TAAACAA"], ["CGCGAAA", "TAAACAA"]))
other = T["s_phase"]["other"]["tfs"]
parts = [("CGCGAA[A] and TAAACAA is kept in S with Swi4, Swi6, Fkh2 and Hir1 over-represented", s_ok),
         ("among its non-histone genes Swi4, Mbp1 and Fkh2 are below 10^-3 and Hir1 is not",
          all(other.get(t, 1) < 1e-3 for t in ("SWI4", "MBP1", "FKH2")) and other.get("HIR1", 1) >= 1e-3)]
claims["c4"] = {"parts": parts}

# c5: S/G2 and G2/M
fkh_sg2 = any("AAACA" in m or "TGTTT" in m for c in kept["SG2"] for m in c["motifs"] if "FKH2" in c["over_tfs"])
parts = [("a Fkh motif is kept in S/G2 with Fkh2 over-represented", fkh_sg2),
         ("GTAAACA and TTAGGAA is kept in G2/M with Fkh1, Fkh2, Mcm1 and Ndd1 over-represented",
          kept_with("G2M", ["GTAAACA", "TTAGGAA"], ["FKH1", "FKH2", "MCM1", "NDD1"]))]
claims["c5"] = {"parts": parts}

# c6: Fkh2 is more prominent than Fkh1 in G2/M
f = T["fkh"]
claims["c6"] = {"parts": [(f"the p-value of Fkh2 ({f['FKH2']:.1e}) is at least 100 times smaller than that of Fkh1 ({f['FKH1']:.1e})",
                           f["FKH2"] * 100 < f["FKH1"])]}

# c7: M/G1
parts = [("TTAGGAAA is kept in M/G1 with Mcm1 over-represented", kept_with("MG1", ["TTAGGAAA"], ["MCM1"])),
         ("TGAAACA[A] and CCAGCA is kept in M/G1 with Swi5, Ste12 and Dig1 over-represented",
          any(kept_with("MG1", m, ["SWI5", "STE12", "DIG1"]) for m in (["TGAAACA", "CCAGCA"], ["TGAAACAA", "CCAGCA"]))),
         ("AAACGC and ATAATTA is kept in M/G1 with Mcm1 and Swi4 over-represented", kept_with("MG1", ["AAACGC", "ATAATTA"], ["MCM1", "SWI4"]))]
claims["c7"] = {"parts": parts}

# c8: Met4 with the histone promoters
hp = T["histone_promoters"]["tfs"]
claims["c8"] = {"parts": [(f"{tf.capitalize()} is over-represented for the histone promoters (p < 10^-2)", tf in hp) for tf in ("MET4", "SWI4", "HIR1", "HIR2")]}

# c9: CGCGTC
c = set(T["cgcgtc_tfs"])
claims["c9"] = {"parts": [("CGCGTC is in the lists of at least five TFs", len(c) >= 5),
                          ("among them Swi4, Swi6 and Mbp1", {"SWI4", "SWI6", "MBP1"} <= c)]}

out = {k: {"result": result(v["parts"]), "test_detail": detail(v["parts"]),
           "parts": [{"name": n, "holds": bool(ok)} for n, ok in v["parts"]]} for k, v in claims.items()}
Path(sys.argv[3]).write_text(json.dumps(out, indent=1) + "\n")
for k, v in out.items():
    print(k, v["result"], "|", v["test_detail"])
