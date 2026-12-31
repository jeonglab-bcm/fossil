"""Are the KEGG and BioCarta gene sets of the MSigDB release of the paper's time those of v6.0?

  python3 msigdb_v4.py V4_DIR V6_DIR > msigdb_v4.txt

V6_DIR: the pipeline's downloads (c2.cp.kegg.v6.0.symbols.gmt, c2.cp.biocarta.v6.0.symbols.gmt).
V4_DIR: the same two files of MSigDB v4.0 (May 2013, the release current when the paper was
written). The Broad download server no longer has releases before 6.0; the v4.0 files are
mirrored in a public GitHub repository:
  https://raw.githubusercontent.com/pcingola/Epistasis/master/data/gene_sets/c2.cp.kegg.v4.0.symbols.gmt
  https://raw.githubusercontent.com/pcingola/Epistasis/master/data/gene_sets/c2.cp.biocarta.v4.0.symbols.gmt
Not run by the pipeline.
"""
import hashlib
import sys
from pathlib import Path

v4, v6 = map(Path, sys.argv[1:3])
P15 = """KEGG_MELANOGENESIS BIOCARTA_SRCRPTP_PATHWAY BIOCARTA_AKAP13_PATHWAY BIOCARTA_RARRXR_PATHWAY BIOCARTA_VIP_PATHWAY
KEGG_FATTY_ACID_METABOLISM BIOCARTA_G1_PATHWAY KEGG_LINOLEIC_ACID_METABOLISM KEGG_LYSOSOME BIOCARTA_P53_PATHWAY BIOCARTA_PYK2_PATHWAY
BIOCARTA_GABA_PATHWAY BIOCARTA_FEEDER_PATHWAY BIOCARTA_RNA_PATHWAY BIOCARTA_IL5_PATHWAY""".split()


def read(path):
    return {l.split("\t")[0]: set(l.rstrip("\n").split("\t")[2:]) for l in open(path)}


total = changed = 0
for coll in ("kegg", "biocarta"):
    fa, fb = v4 / f"c2.cp.{coll}.v4.0.symbols.gmt", v6 / f"c2.cp.{coll}.v6.0.symbols.gmt"
    ha, hb = (hashlib.sha256(f.read_bytes()).hexdigest() for f in (fa, fb))
    a, b = read(fa), read(fb)
    print(f"{coll}: v4.0 {len(a)} sets (sha256 {ha[:16]}), v6.0 {len(b)} sets (sha256 {hb[:16]}); "
          f"files {'identical' if ha == hb else 'differ'}; same set names: {set(a) == set(b)}")
    total += len(a)
    for k in sorted(a):
        if a[k] != b.get(k):
            changed += 1
            print(f"  {k}: only in v4.0 {sorted(a[k] - b[k])}, only in v6.0 {sorted(b[k] - a[k])}"
                  f"{' (one of the 15 pathways of Table 2)' if k in P15 else ''}")
both = {**read(v4 / "c2.cp.kegg.v4.0.symbols.gmt"), **read(v4 / "c2.cp.biocarta.v4.0.symbols.gmt")}
six = {**read(v6 / "c2.cp.kegg.v6.0.symbols.gmt"), **read(v6 / "c2.cp.biocarta.v6.0.symbols.gmt")}
print(f"{total} sets in v4.0; {changed} differ from v6.0; of the 15 pathways of Table 2, "
      f"{sum(both[k] != six[k] for k in P15)} differ")
