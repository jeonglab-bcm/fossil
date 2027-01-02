# corscor

Correlation scoring (CorScor) for gene pairs with joint differential expression: pairs of genes that
separate two phenotypes together but not one gene at a time.

The method is from Dettling M, Gabrielson E, Parmigiani G (2005) Searching for differentially expressed
gene combinations. *Genome Biology* 6:R88, [doi:10.1186/gb-2005-6-10-r88](https://doi.org/10.1186/gb-2005-6-10-r88).
The authors released it as an R package named `corscor` on a page of ETH Zurich that no longer exists.
No copy of that package was found (2026-12-30). This package is written again from the paper's text. It
holds none of the authors' code, and it was checked against the paper's tables and figures, not against
the original package: see the [reproduction](../figure-reproduction/README.md).

## Install

```r
# install.packages("remotes")
remotes::install_github("jeonglab-bcm/fossil/PMC1257471/package")
```

It needs R 4.3 or later and a C compiler (the logistic regressions are compiled). It imports only
packages that come with R.

## Quick start

```r
library(corscor)
x <- as.matrix(read.csv(example_path("example_expression.csv"), row.names = 1))  # samples x genes
y <- read.csv(example_path("example_classes.csv"))$class                          # two classes

fit <- corscor(x, y, type = "gap")       # or type = "onoff"
top_pairs(fit, 3)
plot_pair(x, y, "gapA", "gapB")

null <- corscor_null(x, y, type = "gap", B = 100, seed = 1)
exceedance(pair_scores(x, y, "gap"), null)
```

The [tutorial](tutorial/TUTORIAL.md) walks through the example data, the comparison with the expected
output, the permutation null, the heat map and the logistic-regression scores.

## Functions

| Function | Does |
| --- | --- |
| `corscor()` | The three correlation matrices and the score of every pair: Equation (1), `abs(rho0 + rho1 - alpha * rho)` with Pearson correlations (gap/substitution), or Equation (2), `abs(rho1 - rho0)` with Spearman correlations (on/off). |
| `top_pairs()`, `top_genes()` | The best pairs with their correlations; the genes of the best pairs. |
| `pair_scores()`, `pair_index()` | All scores as one vector (fast, for many genes), and the gene indices of its entries. |
| `corscor_null()` | The permutation null distribution, averaged within rank over the permutations. |
| `exceedance()`, `tail_p()` | Pairs beyond quantiles of the null (the paper's Table 3); share of null scores above a score. |
| `predictive_scores()` | The logistic-regression scores the paper compares with (Equations 4 and 5). |
| `simulate_pairs()`, `roc_curve()`, `auc()` | The simulation behind the paper's power analysis. |
| `plot_pair()`, `plot_heatmap()`, `pc_line()`, `heatmap_order()` | The paper's scatterplot and heat map displays. |
| `standardize_arrays()` | Mean 0 and variance 1 for each sample across genes. |

## Why R

The authors' code was an R package, and the paper names R's `cor` as the routine the method rests on.
Following the rule of the reproduction (R when the authors' code is R), this package is in R. The
logistic regressions of the comparison method are in C, written for this package after `stats::glm.fit`
(same start values, same stopping rule) and tested against it.

## Example data

`inst/extdata/` holds a synthetic data set of 24 samples and 10 genes with two planted pairs, and the
scores those pairs must get, which follow from how the data are built
([README](inst/extdata/README.md), `scripts/make_example_data.R`). The paper's data are not in the
package.

## Tests

```r
testthat::test_local()   # from the package folder; R CMD check runs them too
```

## Licence and citation

MIT for this code. Cite the paper for the method:

> Dettling M, Gabrielson E, Parmigiani G. Searching for differentially expressed gene combinations.
> Genome Biology 2005, 6:R88. doi:10.1186/gb-2005-6-10-r88
