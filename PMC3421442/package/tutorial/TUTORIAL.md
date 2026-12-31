<!-- Generated from tutorial.ipynb by check_package.py --write. Do not edit by hand. -->

# indi-ddi tutorial

`indi-ddi` implements INDI (INferring Drug Interactions). It scores a pair of drugs by how similar the pair is to pairs that are known to interact: for every two drug-drug similarity measures it takes the best match among the known interactions, and a logistic regression weights these features into one score. The package was written from the paper's text; the authors' code was never released.

> Gottlieb A, Stein GY, Oron Y, Ruppin E, Sharan R. INDI: a computational framework for inferring drug interactions and their associated recommendations. *Mol Syst Biol* 8:592 (2012). doi:10.1038/msb.2012.26

This is research software. It does not give clinical advice.

## 1. Install

Install the package from its folder in the repository:

```bash
pip install "git+https://github.com/jeonglab-bcm/fossil#subdirectory=PMC3421442/package"
```

Or with uv:

```bash
uv pip install "git+https://github.com/jeonglab-bcm/fossil#subdirectory=PMC3421442/package"
```

It needs Python 3.10 or later and NumPy. This notebook was run in a fresh environment with the package installed from its wheel. Check the version:

```python
import numpy as np
import indi_ddi as indi

print("indi-ddi", indi.__version__)
```

```text
indi-ddi 0.1.0
```

## 2. The example input

The package ships a small synthetic example: 40 drugs, a matrix of known interactions, two similarity measures (`structure` and `target`) and 20 query pairs. `indi.example_path(name)` returns each file. `data/README.md` says how they were made.

```python
names = ["structure", "target"]
known = indi.read_matrix(indi.example_path("interactions.tsv"))
sims = [indi.read_matrix(indi.example_path(f"similarity_{n}.tsv")) for n in names]
pairs = indi.read_pairs(indi.example_path("query_pairs.csv"))

print("drugs:", known.shape[0])
print("known interactions:", len(indi.known_pairs(known)))
print("similarity measures:", names)
print("query pairs:", len(pairs), "first five:", pairs[:5].tolist())
print("structure similarity of drugs 0 and 1:", sims[0][0, 1], " of drugs 0 and 10:", sims[0][0, 10])
```

```text
drugs: 40
known interactions: 161
similarity measures: ['structure', 'target']
query pairs: 20 first five: [[0, 10], [0, 24], [3, 10], [3, 14], [4, 7]]
structure similarity of drugs 0 and 1: 0.579  of drugs 0 and 10: 0.33
```

## 3. Run the method

`pair_features` gives the features of each query pair: one column for every ordered pair of measures. A column `A|B` holds the largest `sqrt(A(d1, i) * B(d2, j))` over the known interactions `(i, j)`; a query pair that is itself a known interaction leaves itself out.

```python
features = indi.pair_features(sims, known, pairs)
columns = indi.feature_names(names)
print(f"{'pair':<10}" + "".join(f"{c:>22}" for c in columns) + "   known")
for (a, b), row in zip(pairs[:8], features[:8]):
    print(f"{f'{a}, {b}':<10}" + "".join(f"{v:>22.4f}" for v in row) + f"   {'yes' if known[a, b] else 'no'}")
```

```text
pair         structure|structure      structure|target      target|structure         target|target   known
0, 10                     0.9716                0.9628                0.9716                0.9628   yes
0, 24                     0.9187                0.8659                0.9370                0.9370   no
3, 10                     0.9716                0.9628                0.9716                0.9628   yes
3, 14                     0.9695                0.9654                0.9695                0.9654   yes
4, 7                      0.8400                0.6917                0.7927                0.8070   no
4, 8                      0.9560                0.9560                0.9022                0.9022   no
4, 18                     0.9716                0.9560                0.9716                0.9450   yes
6, 26                     0.6353                0.8373                0.9566                0.9566   no
```

## 4. Compare with the expected output

The expected features ship with the package. They were computed straight from the formula with plain loops by `scripts/make_example_data.py`, not by this package, so a match is a real check.

```python
import csv

with open(indi.example_path("expected_features.csv"), newline="") as f:
    expected = np.array([[float(r[c]) for c in columns] for r in csv.DictReader(f)])

matches = int((np.abs(features - expected).max(axis=1) < 1e-9).sum())
print(f"{matches} of {len(expected)} query pairs match the expected features")
assert matches == len(expected)
```

```text
20 of 20 query pairs match the expected features
```

## 5. Cross validation and prediction

`cross_validate` runs one 10-fold cross validation: the known interactions against an equal number of random pairs that are not known to interact. `score_all_pairs` trains on all known interactions and scores every other pair. Both draw random negative sets, so they take a seeded generator.

```python
cv = indi.cross_validate(sims, known, np.random.default_rng(0))
best = indi.best_f1(cv["scores"], cv["labels"])
print(f"pairs: {len(cv['labels'])}  AUC: {cv['auc']:.3f}")
print(f"best F1 {best['f1']:.3f} at cutoff {best['cutoff']:.3f}: precision {best['precision']:.3f}, recall {best['recall']:.3f}")

pred = indi.score_all_pairs(sims, known, np.random.default_rng(0))
# In the example, interactions are common between groups 0 and 1 and between groups 2 and 3 (10 drugs each).
linked = np.array([(a // 10, b // 10) in ((0, 1), (2, 3)) for a, b in pred["pairs"]])
top = np.argsort(-pred["scores"], kind="stable")[:20]
print("pairs scored:", len(pred["scores"]), " of them between linked groups:", int(linked.sum()))
print("between linked groups among the 20 best-scored pairs:", int(linked[top].sum()))
print(f"AUC of the score for 'between linked groups': {indi.auc(pred['scores'], linked):.3f}")
```

```text
pairs: 322  AUC: 0.871
best F1 0.832 at cutoff 0.606: precision 0.803, recall 0.863
pairs scored: 619  of them between linked groups: 57
between linked groups among the 20 best-scored pairs: 13
AUC of the score for 'between linked groups': 0.957
```

The example has no hidden true interactions to find, but it has structure: the pairs between linked groups that happen not to be in the known set are 9% of the scored pairs and 13 of the 20 best-scored ones.

## 6. From the command line

The same features from `indi-ddi features`. Without `-o` it writes the CSV to standard output.

```python
d = indi.example_path().parent
!indi-ddi features --known "{d}/interactions.tsv" --similarity structure="{d}/similarity_structure.tsv" --similarity target="{d}/similarity_target.tsv" --pairs "{d}/query_pairs.csv" | head -4
```

```text
drug1,drug2,structure|structure,structure|target,target|structure,target|target
0,10,0.971596624,0.962808392,0.971596624,0.962808392
0,24,0.918694726,0.865923784,0.937016542,0.937016542
3,10,0.971596624,0.962808392,0.971596624,0.962808392
```

`indi-ddi score` trains and writes `drug1,drug2,score` for every pair that is not a known interaction, highest first.

## 7. Your own data

- **Known interactions:** a square matrix of 0 and 1, one row and column per drug, symmetric, with an empty diagonal. Tab, comma or space separated, no header.
- **Similarities:** one square matrix per measure over the same drugs, in the same order, with values of 0 or more. The paper scales every measure to [0, 1] and uses seven (chemical, ligand, side effect, ATC, target sequence, target distance in a protein network, target GO terms).
- **Options that matter:** the drugs the negative pairs are drawn from (`drugs=` in `cross_validate`, `negative_drugs=` in `score_all_pairs`; by default the drugs with a known interaction), the number of folds, and the seed. Pairs that interact but are missing from your known set count as negatives and lower the AUC.
- **Output:** `pair_features` returns one row per pair and one column per ordered pair of measures (`feature_names`). `cross_validate` returns `pairs`, `labels`, `fold`, `scores` and `auc`. `score_all_pairs` returns `pairs` and `scores`, the logistic regression's probability that a pair interacts. `best_f1` gives the cutoff the paper uses to call a pair predicted.

```bash
indi-ddi score --known my_interactions.tsv --similarity chem=my_chem.tsv --similarity target=my_target.tsv -o scores.csv
```

To see the method on the paper's own data (807 drugs, seven measures), with the comparison against the published tables and figures, open the reproduction: <https://github.com/jeonglab-bcm/fossil/tree/main/PMC3421442>.
