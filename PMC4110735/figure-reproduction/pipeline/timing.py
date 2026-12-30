"""Fig. 5: CPU time of GeCON and ARACNE against the number of genes, 50 time points.

The paper's Java programs are gone; this times the gecon package (Python, NumPy) and minet's ARACNE (R,
C++, including the mutual-information matrix). Sizes are the six points of Fig. 5. Two kinds of input:

- rows: random log-normal matrices (seed 1), values with no structure. These are the times Fig. 5 is drawn
  from.
- structured (with --structured DOWNLOADS): expression simulated with the GeneNetWeaver port, as the paper
  says it did ("in-silico expression datasets using the Marbach platform"). GNW's kinetic network files
  stop at 100 genes, so a matrix of n genes is ceil(n / 100) blocks, each one of the ten 100-gene DREAM3
  and DREAM4 networks simulated with its own seed (3 time series of 21 points; the first 50 points are
  kept), stacked and cut to n genes. Genes of one block are co-regulated; genes of two blocks are not.
  This measures whether the run times, and ARACNE's data-processing step above all, depend on the values.

Usage: timing.py OUT.json [--sizes 250,1000,...] [--reps 3] [--rscript Rscript] [--structured DOWNLOADS] [--jobs N] [--cache FILE.npy]
"""
import json, os, platform, subprocess, sys, tempfile, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import gecon

SIZES = [250, 1000, 1500, 2000, 2585, 3000]
BLOCK_NETS = [("dream4net", f"insilico_size100_{i}") for i in range(1, 6)] + \
             [("dream3net", f"InSilicoSize100-{n}") for n in ("Ecoli1", "Ecoli2", "Yeast1", "Yeast2", "Yeast3")]
BLOCK_SEED = 3000


def block(args):
    downloads, b = args
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gnw_sim
    folder, net = BLOCK_NETS[b % len(BLOCK_NETS)]
    _, X, _, _, _ = gnw_sim.simulate_dream4(os.path.join(downloads, folder, net + ".xml"), 3, BLOCK_SEED + b)
    return X[:, :50]


def structured(downloads, nmax, jobs):
    nb = -(-nmax // 100)
    with ProcessPoolExecutor(jobs) as ex:
        return np.concatenate(list(ex.map(block, [(downloads, b) for b in range(nb)])), axis=0)


def measure(X, reps, rscript, here):
    ts = []
    for _ in range(reps):
        t0 = time.process_time()
        gecon.gecon(X)
        ts.append(time.process_time() - t0)
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "x.tsv")
        with open(p, "w") as f:
            f.write("gene\t" + "\t".join(f"t{i}" for i in range(X.shape[1])) + "\n")
            for i, row in enumerate(X):
                f.write(f"g{i}\t" + "\t".join(f"{v:.6g}" for v in row) + "\n")
        r = subprocess.run([rscript, os.path.join(here, "timing.R"), p, str(reps)], check=True, capture_output=True, text=True)
        mim, ar, tot = [float(v) for v in r.stdout.split()]
    return {"genes": int(X.shape[0]), "gecon_s": round(float(np.median(ts)), 3), "aracne_mim_s": mim, "aracne_s": ar, "aracne_total_s": tot}


def main():
    out = sys.argv[1]
    opt = lambda name, default: sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default
    sizes = [int(s) for s in opt("--sizes", ",".join(map(str, SIZES))).split(",")]
    reps, rscript, downloads, jobs = int(opt("--reps", 3)), opt("--rscript", "Rscript"), opt("--structured", None), int(opt("--jobs", os.cpu_count() or 1))
    here = os.path.dirname(os.path.abspath(__file__))
    cache = opt("--cache", None)  # keep the simulated matrix (.npy) between runs of this script
    if downloads and cache and os.path.exists(cache):
        S = np.load(cache)
    else:
        S = structured(downloads, max(sizes), jobs) if downloads else None  # simulated before anything is timed
        if cache and S is not None:
            np.save(cache, S)
    rng = np.random.default_rng(1)
    rows, srows = [], []
    for n in sizes:
        rows.append(measure(np.exp(rng.normal(size=(n, 50))), reps, rscript, here))
        print(rows[-1], flush=True)
        if S is not None:
            srows.append(measure(S[:n], reps, rscript, here))
            print("structured", srows[-1], flush=True)
    cpu = platform.processor() or platform.machine()
    try:
        info = [l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")]
        if not info:  # ARM kernels print no model name there
            lines = subprocess.run(["lscpu"], capture_output=True, text=True).stdout.splitlines()
            info = [" / ".join(dict.fromkeys(l.split(":", 1)[1].strip() for l in lines if l.strip().startswith("Model name")))]
        cpu = f"{info[0]} ({platform.machine()})" if info and info[0] else cpu
    except Exception:
        pass
    res = {"note": "re-measured; times depend on the machine", "cpu": cpu, "reps": reps,
           "clock": "CPU seconds of the process (user + system), one thread; the median of the repeats", "rows": rows}
    if S is not None:
        res["structured"] = {"input": f"GNW-port simulations: blocks of 100 genes from {len(BLOCK_NETS)} DREAM3 and DREAM4 networks, "
                                      f"seed {BLOCK_SEED} + block number, the first 50 time points", "rows": srows}
    json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
