# Example data

| File | What it is |
| --- | --- |
| `interactions.tsv` | Example input: a 40 x 40 matrix of known interactions between 40 synthetic drugs (1 = known to interact), tab-separated, no header. Symmetric, empty diagonal. |
| `similarity_structure.tsv`, `similarity_target.tsv` | Example input: two drug-drug similarity measures over the same 40 drugs, values in [0, 1], symmetric, 1 on the diagonal. |
| `query_pairs.csv` | Example input: 20 drug pairs to score (columns `drug1`, `drug2`, 0-based row numbers); 10 are known interactions and 10 are not. |
| `expected_features.csv` | Expected output: the four INDI features of each query pair (`structure|structure`, `structure|target`, `target|structure`, `target|target`). |

## Where it comes from

- Input: synthetic, written by `scripts/make_example_data.py`. The 40 drugs form four groups of 10. Both measures are high inside a group and low between groups, with a few drugs moved to another group in each measure. Interactions are common between groups 0 and 1 and between groups 2 and 3 (probability 0.7) and rare elsewhere (0.03). Nothing comes from the paper's data, whose licence (CC BY-NC-SA 3.0) differs from the package's.
- Expected output: computed by the same script straight from the paper's formula, with plain loops and no code from this package: the square root of the largest `S1(d1, i) * S2(d2, j)` over the known interactions `(i, j)`, in both orders, leaving out the query pair itself.
- Licence: synthetic data, released with the package under its licence (MIT).

Compare at an absolute tolerance of 1e-9: the expected file holds 9 decimals.
