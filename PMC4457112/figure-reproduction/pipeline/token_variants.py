#!/usr/bin/env python3
"""One-off search (not run by main.nf): unique title/abstract n-grams of the training sample under
tokenization variants. Writes the variants into a JSON file; output/token_variants.json is its record.
Usage: token_variants.py DATA_DIR/train_sample.parquet OUT.json [VARIANT ...]
"""
import json, os, re, sys, hashlib
import numpy as np, pyarrow.parquet as pq
from concurrent.futures import ProcessPoolExecutor
from rctconf.features import STOPWORDS
TOK = re.compile(r"[a-z0-9]+")
LABEL = re.compile(r"\b[A-Z][A-Z /&,-]{2,}:\s")
SENT = re.compile(r"[.;:!?]\s|[()\[\]]")
SENT_C = re.compile(r"[.;:!?,]\s|[()\[\]]")
SENT_P = re.compile(r"[.!?]\s")
def toks(t, drop_num=False, drop_1=False):
    out = [w for w in TOK.findall(t.lower()) if w not in STOPWORDS]
    if drop_num: out = [w for w in out if not w.isdigit()]
    if drop_1: out = [w for w in out if len(w) > 1]
    return out
def segs(t, mode):
    if mode == "none": return [t]
    return {"sent": SENT, "sentc": SENT_C, "sentp": SENT_P}[mode].split(t)
VARIANTS = {"current": dict(seg="none"), "no_labels": dict(seg="none", nolab=True),
            "sentence": dict(seg="sent"), "sentence_comma": dict(seg="sentc"),
            "sentence_period": dict(seg="sentp"), "drop_numbers": dict(seg="none", drop_num=True), "drop_1char": dict(seg="none", drop_1=True),
            "sentence_drop_numbers": dict(seg="sent", drop_num=True)}
def h(field, n, g):
    return int.from_bytes(hashlib.blake2b(f"{field}{n}\x1f{g}".encode(), digest_size=8).digest(), "little")
def work(args):
    path, start, stop, v = args
    t = pq.read_table(path, columns=["title", "abstract"]).slice(start, stop - start).to_pylist()
    o = {f"{f}_{n}": set() for f in ("title", "abstract") for n in (1, 2, 3)}
    for r in t:
        for f in ("title", "abstract"):
            txt = r[f] or ""
            if v.get("nolab") and f == "abstract": txt = LABEL.sub(" ", txt)
            for sg in segs(txt, v["seg"]):
                tk = toks(sg, v.get("drop_num"), v.get("drop_1"))
                for n in (1, 2, 3):
                    for i in range(len(tk) - n + 1):
                        o[f"{f}_{n}"].add(h(f, n, " ".join(tk[i:i + n])))
    return {k: np.fromiter(s, dtype=np.uint64, count=len(s)) for k, s in o.items()}
if __name__ == "__main__":
    path, out = sys.argv[1], sys.argv[2]
    which = sys.argv[3:] or list(VARIANTS)
    N = pq.ParquetFile(path).metadata.num_rows
    res = json.load(open(out)) if os.path.exists(out) else {}
    for name in which:
        v = VARIANTS[name]
        jobs = [(path, s, min(s + 20000, N), v) for s in range(0, N, 20000)]
        acc = {}
        with ProcessPoolExecutor(3) as ex:
            for part in ex.map(work, jobs):
                for k, a in part.items():
                    acc[k] = np.unique(np.concatenate([acc[k], a])) if k in acc else np.unique(a)
        res[name] = {k: int(len(a)) for k, a in acc.items()}
        res[name]["total"] = sum(res[name].values())
        print(name, res[name], flush=True)
        json.dump(res, open(out, "w"), indent=1)
