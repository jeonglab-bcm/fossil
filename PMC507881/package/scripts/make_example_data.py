#!/usr/bin/env python3
"""Write the bundled example input and its expected output.

The input is synthetic. 400 promoters of 300 random bases; genes g001-g040 form the gene set "early" and
g041-g080 the set "late". Three made-up factors bind some of them, and each factor's motif is written twice
into the promoters it binds:

  TFA  AACGCGT  early genes g001-g030
  TFB  GTAAACA  early genes g011-g040
  TFC  CCAGCAA  late genes  g041-g070

so 20 early genes (g011-g030) carry both AACGCGT and GTAAACA. Genes with a planted motif follow a common
expression profile; the others are noise. The constant background is 200 of the genes outside both sets.

The expected output is computed here without the package: words are counted with str.find on both strands,
the chi-square and the hypergeometric tail are written out from their formulas. The package's tests compare
its results with these numbers.

Run from the package folder: python3 scripts/make_example_data.py
"""

import json
import math
import random
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "src" / "combireg" / "data"
N, LENGTH, TIMES = 400, 300, 10
GENES = [f"g{i:03d}" for i in range(1, N + 1)]
EARLY, LATE = GENES[:40], GENES[40:80]
PLANT = {"TFA": ("AACGCGT", GENES[0:30]), "TFB": ("GTAAACA", GENES[10:40]), "TFC": ("CCAGCAA", GENES[40:70])}
COMP = str.maketrans("ACGT", "TGCA")


def revcomp(w):
    return w.translate(COMP)[::-1]


def count(seq, word):
    """Start positions of the word on either strand; a palindrome is counted once."""
    n = 0
    for w in {word, revcomp(word)}:
        i = seq.find(w)
        while i >= 0:
            n += 1
            i = seq.find(w, i + 1)
    return n


def yates(a, b, c, d):
    n = a + b + c + d
    return n * (abs(a * d - b * c) - n / 2) ** 2 / ((a + b) * (c + d) * (a + c) * (b + d))


def chi2_p(x):
    return math.erfc(math.sqrt(x / 2))  # upper tail of chi-square with 1 degree of freedom


def hypergeom_upper(K, T, k, t):
    return sum(math.comb(T, i) * math.comb(K - T, k - i) for i in range(t, min(k, T) + 1)) / math.comb(K, k)


def main():
    rng = random.Random(20040728)
    seqs = {g: [rng.choice("ACGT") for _ in range(LENGTH)] for g in GENES}
    for tf, (motif, genes) in PLANT.items():
        slots = {"TFA": (30, 150), "TFB": (60, 200), "TFC": (90, 240)}[tf]
        for g in genes:
            for pos in slots:
                seqs[g][pos:pos + len(motif)] = motif
    seqs = {g: "".join(s) for g, s in seqs.items()}
    with open(DATA / "promoters.fasta", "w") as f:
        for g, s in seqs.items():
            f.write(f">{g}\n{s}\n")

    # ChIP p-values: 0.001 for the promoters a factor binds, and for five promoters without its motif
    noise = {"TFA": GENES[100:105], "TFB": GENES[110:115], "TFC": GENES[120:125]}
    with open(DATA / "chip.csv", "w") as f:
        f.write("gene," + ",".join(PLANT) + "\n")
        for g in GENES:
            row = ["0.001" if g in PLANT[tf][1] or g in noise[tf] else f"{0.81 + 0.18 * rng.random():.3f}" for tf in PLANT]
            f.write(g + "," + ",".join(row) + "\n")

    with open(DATA / "gene_sets.csv", "w") as f:
        f.write("gene,set\n")
        for g in EARLY:
            f.write(f"{g},early\n")
        for g in LATE:
            f.write(f"{g},late\n")

    background = GENES[200:400]
    (DATA / "background.txt").write_text("\n".join(background) + "\n")

    planted = set(GENES[0:40])
    planted_late = set(GENES[40:70])
    with open(DATA / "expression.csv", "w") as f:
        f.write("gene," + ",".join(f"t{i}" for i in range(TIMES)) + "\n")
        for g in GENES:
            if g in planted:
                v = [100 + 60 * math.sin(2 * math.pi * i / TIMES) + rng.gauss(0, 6) for i in range(TIMES)]
            elif g in planted_late:
                v = [100 + 60 * math.cos(2 * math.pi * i / TIMES) + rng.gauss(0, 6) for i in range(TIMES)]
            else:
                v = [100 + rng.gauss(0, 30) for _ in range(TIMES)]
            f.write(g + "," + ",".join(f"{x:.2f}" for x in v) + "\n")

    # ---- expected output, without the package
    outside = GENES[80:]
    expected = {"single": [], "combinations": [], "tfs": []}
    for tf, (motif, genes) in PLANT.items():
        the_set = EARLY if tf != "TFC" else LATE
        fg = [g for g in the_set if g in genes]
        non = [g for g in outside if g not in noise[tf]]
        k = len(motif)
        a = sum(count(seqs[g], motif) for g in fg)
        c = sum(count(seqs[g], motif) for g in non)
        # positions where a word of length k can start, both strands; a palindromic position counts once,
        # which the package does by counting each position once under its canonical word
        na = sum(len(seqs[g]) - k + 1 for g in fg)
        nc = sum(len(seqs[g]) - k + 1 for g in non)
        x = yates(a, na - a, c, nc - c)
        expected["single"].append({"tf": tf, "set": "early" if tf != "TFC" else "late", "motif": motif,
                                   "a": a, "b": na - a, "c": c, "d": nc - c, "chi2": x, "p": chi2_p(x)})
    for name, the_set, motifs in (("early", EARLY, ["AACGCGT", "GTAAACA"]), ("early", EARLY, ["AACGCGT"]),
                                  ("late", LATE, ["CCAGCAA"])):
        has = lambda g: all(count(seqs[g], m) > 0 for m in motifs)
        with_fg = sorted(g for g in the_set if has(g))
        a, c = len(with_fg), sum(has(g) for g in background)
        x = yates(a, len(the_set) - a, c, len(background) - c)
        expected["combinations"].append({"set": name, "motifs": motifs, "a": a, "b": len(the_set) - a, "c": c,
                                         "d": len(background) - c, "chi2": x, "p": chi2_p(x), "genes": with_fg})
        for tf in PLANT:
            bound = set(PLANT[tf][1]) | set(noise[tf])
            t = len(bound & set(with_fg))
            expected["tfs"].append({"set": name, "motifs": motifs, "tf": tf, "K": N, "T": len(bound), "k": a, "t": t,
                                    "p": hypergeom_upper(N, len(bound), a, t)})
    (DATA / "expected.json").write_text(json.dumps(expected, indent=1) + "\n")


if __name__ == "__main__":
    main()
