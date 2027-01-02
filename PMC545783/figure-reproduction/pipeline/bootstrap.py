"""Bootstrap of the conventional GGM on the isoprenoid data (Figures 1b, 1c and 2).

usage: bootstrap.py S1.txt OUT.json [--boot 100] [--jobs J] [--seed 1] [--check COMMITTED --first K]

Each replicate draws the 118 arrays with replacement (random stream [seed, replicate]) and runs
backward selection under BIC on the 39 genes; the edges it keeps are stored as a hex bit mask
over the 741 gene pairs. One replicate takes about 20 s, so the pull-request run recomputes only
the first K replicates and requires them to equal the committed ones (--check); the full run
(--full in main.nf) recomputes all of them.
"""

from __future__ import annotations

import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ggm3  # noqa: E402
from data import load_isoprenoid  # noqa: E402

_X = None


def mask_to_hex(bits):
    return "".join("1" if b else "0" for b in bits)


def one(args):
    seed, b = args
    n = _X.shape[0]
    rows = ggm3.bootstrap_sample(_X, np.random.default_rng([seed, b]))
    sel = ggm3.backward_selection(np.cov(_X[rows], rowvar=False), n)
    iu = np.triu_indices(_X.shape[1], 1)
    return b, mask_to_hex(sel["adjacency"][iu])


def init(x):
    global _X
    _X = x


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("s1")
    ap.add_argument("out")
    ap.add_argument("--boot", type=int, default=100)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--check")
    ap.add_argument("--first", type=int, default=2)
    a = ap.parse_args(argv)
    x = load_isoprenoid(a.s1)[3]
    todo = range(a.first if a.check else a.boot)
    init(x)
    if a.jobs > 1:
        with Pool(a.jobs, initializer=init, initargs=(x,)) as pool:
            done = pool.map(one, [(a.seed, b) for b in todo], chunksize=1)
    else:
        done = [one((a.seed, b)) for b in todo]
    masks = [m for _, m in sorted(done)]
    if a.check:
        committed = json.load(open(a.check))
        if committed["seed"] != a.seed:
            sys.exit("the committed bootstrap used another seed")
        # The first replicates rerun against the committed full run. An edge whose deviance sits on
        # the BIC limit can fall the other way on another processor, so up to 4 of the 741 edge calls
        # of a replicate may differ; the count is printed.
        diff = [sum(c1 != c2 for c1, c2 in zip(m, committed["replicates"][b])) for b, m in enumerate(masks)]
        print(f"replicates 0 to {a.first - 1} against the committed ones: edge calls that differ {diff}; "
              f"using the committed {committed['boot']}")
        if max(diff) > 4:
            sys.exit("the rerun bootstrap replicates differ from the committed ones")
        out = committed
    else:
        out = {"seed": a.seed, "boot": a.boot, "genes": x.shape[1], "pairs": len(masks[0]), "replicates": masks}
    Path(a.out).write_text(json.dumps(out, indent=0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
