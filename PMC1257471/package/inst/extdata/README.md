# Example data

All three files are synthetic, made by `scripts/make_example_data.R` (in the package source) and released
under the package's MIT licence. They hold no data of the paper.

| File | Content |
| --- | --- |
| `example_expression.csv` | 24 samples in rows, 10 genes in columns. Two gene pairs are planted, `gapA`/`gapB` and `onA`/`onB`; `n1` to `n6` are noise. |
| `example_classes.csv` | The class of each sample: 12 `normal` (class 0), 12 `tumour` (class 1). |
| `expected_scores.csv` | The correlations and scores of the two planted pairs. |

The expected scores do not come from the package. They follow from how the data are built:

- `gapA`, `gapB`: within each class the two genes have Pearson correlation 0.9 exactly, and one class is moved
  so that the correlation over all samples is (0.9 - 1) / 2 = -0.05. Equation (1) of the paper with alpha = 1.5
  gives |0.9 + 0.9 - 1.5 × (-0.05)| = 1.875.
- `onA`, `onB`: in one class `onB` is `onA` with neighbouring ranks swapped, so Spearman's correlation is
  1 - 72/1716; in the other class it is the reverse order, -(1 - 72/1716). Equation (2) gives
  2 - 144/1716 = 1.916083916.
