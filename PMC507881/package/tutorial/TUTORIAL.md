<!-- Generated from tutorial.ipynb by check_package.py --write. Do not edit by hand. -->

# combireg tutorial

`combireg` looks for the DNA words (motifs) that a transcription factor's targets share, for combinations of those motifs that mark a set of genes, and for the factors behind each combination. It is the method of

Kato M, Hata N, Banerjee N, Futcher B, Zhang MQ. Identifying combinatorial regulation of transcription factors and binding motifs. *Genome Biology* 5:R56 (2004). doi:10.1186/gb-2004-5-8-r56

The method has four steps:

1. **Motifs.** For one factor, count every word of 6 to 9 letters in the promoters it binds and in promoters it does not bind. Keep the words that are far more frequent in the bound promoters (chi-square test with Yates' correction, p < 10^-8).
2. **Combinations.** In a gene set, such as the genes of one cell-cycle phase, count the promoters that hold one, two or three of those motifs together, against a background of genes that do nothing. Keep the combinations that are over-represented.
3. **Coherence.** Keep a combination only if the genes that have it rise and fall together more tightly than the gene set as a whole (the ASD score).
4. **Factors.** For each combination, list the factors that bind a significant share of the promoters holding it (hypergeometric test).

This tutorial runs all four on a small synthetic example that ships with the package.

## 1. Install

```bash
pip install "git+https://github.com/jeonglab-bcm/fossil#subdirectory=PMC507881/package"
```

```python
import combireg as cr

print(cr.__version__)
```

```text
0.1.0
```

## 2. The example data

The example is synthetic (see `data/README.md` in the package). There are 400 promoters of 300 random bases. Genes g001 to g040 form the set `early` and g041 to g080 the set `late`. Three made-up factors bind some of them, and each factor's motif is written into the promoters it binds:

| Factor | Motif | Promoters |
| --- | --- | --- |
| TFA | AACGCGT | g001 to g030 |
| TFB | GTAAACA | g011 to g040 |
| TFC | CCAGCAA | g041 to g070 |

So 20 early genes carry both AACGCGT and GTAAACA. The method should find the three motifs, the combination, and the factors.

```python
sequences = cr.read_fasta(cr.example_path("promoters.fasta"))   # {gene: upstream sequence}
chip = cr.read_chip(cr.example_path("chip.csv"))                 # {factor: {gene: binding p-value}}
gene_sets = cr.read_gene_sets(cr.example_path("gene_sets.csv"))  # {set: genes}
background = cr.read_gene_list(cr.example_path("background.txt"))
expression = cr.read_expression(cr.example_path("expression.csv"))  # {gene: profile over time}

print(len(sequences), "promoters of", len(sequences["g001"]), "bases")
print({name: len(genes) for name, genes in gene_sets.items()}, "background:", len(background))
print("factors:", list(chip), "| time points:", len(expression["g001"]))
```

```text
400 promoters of 300 bases
{'early': 40, 'late': 40} background: 200
factors: ['TFA', 'TFB', 'TFC'] | time points: 10
```

## 3. Step 1: the motifs of one factor

The foreground is the early genes that TFA binds (p < 0.01). The background is the genes outside both sets that TFA does not bind (p > 0.8). `single_motifs` counts every 6- to 9-letter word on both strands and returns the over-represented ones, best first.

In each row, `a` is the number of times the word occurs in the foreground and `c` in the background; `b` and `d` count all other words of the same length.

```python
P = cr.Promoters(sequences)
in_a_set = set(gene_sets["early"]) | set(gene_sets["late"])
targets = [g for g in gene_sets["early"] if chip["TFA"][g] < 0.01]
non_targets = [g for g in sequences if g not in in_a_set and chip["TFA"][g] > 0.8]

motifs = cr.single_motifs(P, targets, non_targets, sorted(in_a_set))
for m in motifs:
    print(f"{m['motif']:<9} a={m['a']:<3} c={m['c']:<3} chi2={m['chi2']:7.1f}  p={m['p']:.1e}")
```

```text
AACGCGT   a=70  c=13  chi2=  589.1  p=3.9e-130
GTAAACA   a=43  c=10  chi2=  341.4  p=3.2e-76
CGCGTA    a=27  c=33  chi2=   95.1  p=1.8e-22
GCGTTA    a=25  c=45  chi2=   61.0  p=5.6e-15
```

AACGCGT, the motif written in for TFA, comes first. GTAAACA follows because 20 of TFA's 30 promoters are also bound by TFB: a factor's targets can be rich in a partner's motif. The paper calls this piggy-back binding when the factor has no motif of its own. The shorter words below are pieces of the two motifs with a random neighbour.

A single word can be tested directly:

```python
w = cr.word_test(P, "AACGCGT", targets, non_targets)
print({k: w[k] for k in ("a", "b", "c", "d")}, f"chi2={w['chi2']:.2f} p={w['p']:.2e}")
```

```text
{'a': 70, 'b': 8750, 'c': 13, 'd': 92597} chi2=589.14 p=3.86e-130
```

## 4. Steps 1 to 4 in one call

`find_regulation` runs step 1 for every factor and gene set, then looks in each gene set for combinations of the motifs found, keeps the coherent ones and lists their factors.

```python
result = cr.find_regulation(sequences, chip, gene_sets, background, expression)
print(len(result["motifs"]), "motifs,", len(result["combinations"]), "combinations")
for c in result["combinations"][:6]:
    tfs = ", ".join(t["tf"] for t in c["tfs"])
    print(f"{c['set']:<6} {' + '.join(c['motifs']):<28} a={c['a']:<3} c={c['c']:<2} p={c['p']:.1e}  ASD {c['asd']:.3f} (set {c['asd_of_set']:.3f})  {tfs}")
```

```text
20 motifs, 25 combinations
early  GTAAACA                      a=30  c=6  p=4.2e-30  ASD 0.122 (set 0.125)  TFB, TFA
early  AACGCGT                      a=30  c=8  p=4.2e-28  ASD 0.122 (set 0.125)  TFA, TFB
early  AACGCGT + GTAAACA            a=20  c=0  p=4.0e-24  ASD 0.115 (set 0.125)  TFA, TFB
early  AACGCGT + CGCGTA             a=22  c=2  p=5.3e-24  ASD 0.122 (set 0.125)  TFA, TFB
early  CGCGTA + GTAAACA             a=19  c=0  p=7.8e-23  ASD 0.114 (set 0.125)  TFB, TFA
early  AACGCGT + CGCGTA + GTAAACA   a=17  c=0  p=2.8e-20  ASD 0.112 (set 0.125)  TFA, TFB
```

Read one row: `early  AACGCGT + GTAAACA  a=20 c=0` says that 20 of the 40 early promoters hold both motifs and none of the 200 background promoters does. Its ASD score is below that of the whole set, so the 20 genes move together more tightly than the early genes do as a group. TFA and TFB both bind a significant share of the 20 promoters.

The factors of one combination, with the numbers behind each p-value (K promoters in all, T bound by the factor, k with the combination, t of those bound):

```python
both = next(c for c in result["combinations"] if c["motifs"] == ("AACGCGT", "GTAAACA"))
for t in both["tfs"]:
    print(t["tf"], {k: t[k] for k in ("K", "T", "k", "t")}, f"p={t['p']:.2e}")
print("genes:", both["genes"][0], "to", both["genes"][-1], f"({len(both['genes'])})")
```

```text
TFA {'K': 400, 'T': 35, 'k': 20, 't': 20} p=1.16e-24
TFB {'K': 400, 'T': 35, 'k': 20, 't': 20} p=1.16e-24
genes: g011 to g030 (20)
```

## 5. Check against the expected output

`expected.json` holds what the method must give on these files. It was computed without the package: words counted with `str.find`, the chi-square and the hypergeometric tail written out from their formulas.

```python
import json

expected = json.loads(cr.example_path("expected.json").read_text())
got = {(c["set"], c["motifs"]): c for c in result["combinations"]}
for e in expected["combinations"]:
    c = got[(e["set"], tuple(sorted(e["motifs"])))]
    same = (c["a"], c["c"]) == (e["a"], e["c"]) and abs(c["chi2"] - e["chi2"]) < 1e-9 * e["chi2"] and c["genes"] == e["genes"]
    print(e["set"], " + ".join(e["motifs"]), "expected a, c:", (e["a"], e["c"]), "ours:", (c["a"], c["c"]), "OK" if same else "DIFFERENT")
```

```text
early AACGCGT + GTAAACA expected a, c: (20, 0) ours: (20, 0) OK
early AACGCGT expected a, c: (30, 8) ours: (30, 8) OK
late CCAGCAA expected a, c: (31, 1) ours: (31, 1) OK
```

## 6. The same from the command line

`combireg run` writes `motifs.csv` and `combinations.csv`. `combireg motifs` runs step 1 alone on two gene lists.

```python
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

data = cr.example_path().parent
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([sys.executable, "-m", "combireg", "run", str(data / "promoters.fasta"),
                    "--chip", str(data / "chip.csv"), "--gene-sets", str(data / "gene_sets.csv"),
                    "--background", str(data / "background.txt"), "--expression", str(data / "expression.csv"),
                    "-o", tmp], check=True, capture_output=True)
    rows = list(csv.DictReader(open(Path(tmp) / "combinations.csv")))
for r in rows[:3]:
    print(r["set"], r["motifs"], "a =", r["a"], "c =", r["c"], "factors:", r["tfs"])
```

```text
early GTAAACA a = 30 c = 6 factors: TFB+TFA
early AACGCGT a = 30 c = 8 factors: TFA+TFB
early AACGCGT+GTAAACA a = 20 c = 0 factors: TFA+TFB
```

## 7. On your own data

You need four things:

- **Promoters**: a FASTA file with one upstream sequence per gene. The paper used 600 bases before the start codon, cut where a neighbouring gene begins.
- **Binding**: a table of p-values, one column per factor (ChIP-chip in the paper). Targets have p < 0.01, non-targets p > 0.8.
- **Gene sets**: the groups you want explained, such as the genes that peak in each cell-cycle phase.
- **Background**: genes outside every set that do not change. `cr.constant_genes(expression)` returns the fifth of the genes with the flattest profile; intersect it with the genes outside your sets.

The thresholds are the paper's by default: p < 10^-8 and at least 10 occurrences for a motif, p < 2 x 10^-5 and at least 8 promoters for a combination, p < 10^-2 for a factor. They are arguments of `find_regulation`. For its largest gene set the paper raised them (2 x 10^-15, 60 promoters, 10^-7).

Limits: a motif is an exact word, so a degenerate site shows up as several words. Words longer than 9 letters are found only as their pieces. The p-values are not corrected for the number of words tested.
