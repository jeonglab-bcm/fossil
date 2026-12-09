"""Table 1's curve of another population of the same design, for Fig. 1's wrong-input control.

  other_population.py SEED_JSON OUT_CSV

Reads the per-size-means fit (table1.means) of a seed-spread run (simulate.R --light) and writes
term,intercept,inv_n for figures.R.
"""
import json
import sys

d = json.load(open(sys.argv[1]))
with open(sys.argv[2], "w") as f:
    f.write("term,intercept,inv_n\n")
    for t in ("x", "z"):
        r = {x["param"]: x["estimate"] for x in d["table1"]["means"] if x["term"] == t}
        f.write(f"{t},{r['intercept']!r},{r['inv_n']!r}\n")
