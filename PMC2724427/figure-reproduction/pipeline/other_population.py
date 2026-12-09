"""The per-size means and Table 1's curve of another population of the same design (seed 1), drawn
as Fig. 1's noise-band picture (hypotheses/fig1_seed1.png); the population draw is not a control.

  other_population.py SEED_JSON OUT_CSV

Reads a seed-spread run (simulate.R --light): its per-size means (per_n_means) and its per-size-means
fit (table1.means), and writes term,n,mean,intercept,inv_n for figures.R.
"""
import json
import sys

d = json.load(open(sys.argv[1]))
with open(sys.argv[2], "w") as f:
    f.write("term,n,mean,intercept,inv_n\n")
    for t in ("x", "z"):
        r = {x["param"]: x["estimate"] for x in d["table1"]["means"] if x["term"] == t}
        for m in d["per_n_means"]:
            if m["term"] == t:
                f.write(f"{t},{m['n']!r},{m['mean']!r},{r['intercept']!r},{r['inv_n']!r}\n")
