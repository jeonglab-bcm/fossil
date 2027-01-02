"""Write the bundled example files from the paper's supplement and its Figure 3.

usage: make_example_data.py ADDITIONAL_FILE_1.txt PUBLISHED_VALUES.json OUTDIR

* isoprenoid_expression.csv: Additional data file 1 of Wille et al. 2004 (CC BY 2.0) as a plain
  table, one column per gene and one row per GeneChip; the values are unchanged.
* figure3_published_edges.csv: the edges drawn in the paper's Figure 3, read from the vector
  drawing in the paper's PDF by the reproduction (figure-reproduction/pipeline/read_published.py,
  output published_values.json). It does not come from this package.
* figure3_boxes.csv: the box of the drawing each gene sits in (several genes share some boxes).

Run from the paper folder with the pipeline folder on the path:
  PYTHONPATH=figure-reproduction/pipeline python package/scripts/make_example_data.py \
      sources/oa/gb-2004-5-11-r92-s1.txt figure-reproduction/output/published_values.json \
      package/src/ggm3/data
"""

import csv
import json
import sys
from pathlib import Path

import numpy as np
from data import load_isoprenoid
from networks import box_of


def main(s1, published, outdir):
    out = Path(outdir)
    names, _agi, _pathway, logx = load_isoprenoid(s1)
    x = np.exp(logx)
    with open(out / "isoprenoid_expression.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["chip"] + names)
        for k, row in enumerate(x):
            w.writerow([f"c{k + 1}"] + [f"{v:.10g}" for v in row])
    pub = json.load(open(published))
    panels = {}
    for panel in ("a", "b"):
        for a, b in pub[f"fig3{panel}"]["edges"]:
            panels.setdefault(tuple(sorted((a, b))), []).append(panel)
    with open(out / "figure3_published_edges.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["a", "b", "panel"])
        for (a, b), p in sorted(panels.items()):
            w.writerow([a, b, "+".join(p)])
    with open(out / "figure3_boxes.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["gene", "box"])
        for n in names:
            w.writerow([n, box_of(n)])
    print(len(names), "genes,", len(x), "chips,", len(panels), "published edges")


if __name__ == "__main__":
    main(*sys.argv[1:4])
