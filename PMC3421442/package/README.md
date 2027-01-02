# indi-ddi

INDI (INferring Drug Interactions): score a drug pair by its similarity to pairs of drugs that are known to interact, over several drug-drug similarity measures, and combine the scores with a logistic regression.

The method comes from:

> Gottlieb A, Stein GY, Oron Y, Ruppin E, Sharan R. INDI: a computational framework for inferring drug interactions and their associated recommendations. *Mol Syst Biol* 8:592 (2012). doi:10.1038/msb.2012.26

The authors' MATLAB code was never released. This package implements the method from the paper's text and was checked against the paper's printed results only, not against the original code. Its reproduction (pipeline, results and comparison with the published tables and figures) is at <https://github.com/jeonglab-bcm/fossil/tree/main/PMC3421442>. On the paper's own supplement the non-CYP-related benchmark comes back (AUC 0.96); the CYP-related one does not, for a reason the reproduction describes.

This is research software. It does not give clinical advice.

## Install

```bash
pip install "git+https://github.com/jeonglab-bcm/fossil#subdirectory=PMC3421442/package"
```

Or with uv:

```bash
uv pip install "git+https://github.com/jeonglab-bcm/fossil#subdirectory=PMC3421442/package"
```

Python 3.10 or later. It depends on NumPy only.

Python, not R: the paper's code was MATLAB (`glmfit`), the method needs no R or Bioconductor package, and fossil's default for such a method is Python.

## Use

```python
import numpy as np
import indi_ddi as indi

known = indi.read_matrix(indi.example_path("interactions.tsv"))            # 0/1, symmetric
sims = [indi.read_matrix(indi.example_path(f"similarity_{n}.tsv")) for n in ("structure", "target")]

cv = indi.cross_validate(sims, known, np.random.default_rng(0))            # 10-fold, random negatives
print(cv["auc"])
pred = indi.score_all_pairs(sims, known, np.random.default_rng(0))         # every pair not known to interact
```

From the command line:

```bash
D="$(indi-ddi --example-path)"
indi-ddi features --known "$D/interactions.tsv" --similarity structure="$D/similarity_structure.tsv" \
    --similarity target="$D/similarity_target.tsv" --pairs "$D/query_pairs.csv" -o features.csv
indi-ddi score --known "$D/interactions.tsv" --similarity structure="$D/similarity_structure.tsv" \
    --similarity target="$D/similarity_target.tsv" -o scores.csv
```

The [tutorial](tutorial/TUTORIAL.md) installs the package, runs it on the bundled example input, compares the result with the expected output, and explains the input and output formats.

## Input and output

- Known interactions: a square matrix of 0 and 1, one row and column per drug, symmetric, empty diagonal; tab, comma or space separated, no header.
- Similarities: one square matrix per measure over the same drugs, values of 0 or more (the paper scales each to [0, 1]).
- `features` writes one row per query pair: `drug1`, `drug2` (0-based row numbers) and one column `A|B` per ordered pair of measures. With m measures there are m × m columns (49 for the paper's seven).
- `score` writes `drug1`, `drug2`, `score` for every pair that is not a known interaction, highest score first. The score is the logistic regression's probability; the random negative sets depend on `--seed`.

## What it does, against the paper

| Step | Paper | Here |
| --- | --- | --- |
| Feature | max over known interactions (d1', d2') of the geometric mean of S1(d1, d1') and S2(d2, d2'), both orders, the pair itself left out | `pair_features` |
| Classifier | MATLAB `glmfit`, binomial, logit | `fit_logistic`: the same iteratively reweighted least squares, no penalty |
| Cross validation | 10 folds, an equal number of random negative pairs | `cross_validate`; negatives among the drugs with a known interaction |
| Cutoff | the best F1 of the cross validation | `best_f1` |
| Prediction | train on all known pairs and a negative set, score the rest; a second negative set scores the first | `score_all_pairs` |
| Redundancy filter | drop one drug of the most similar pair until none reaches the Tanimoto cutoff | `nonredundant_drugs` |

The recommendation and CYP predictions of the paper are not in the package: their training labels were never published.

## Licence

MIT. See [LICENSE](LICENSE). The example data are synthetic and described in [data/README.md](src/indi_ddi/data/README.md).
