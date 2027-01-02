corscor: gene pairs with joint differential expression
================

## What the method does

Some genes say nothing about a phenotype one at a time and a lot as a
pair. CorScor, the method of Dettling, Gabrielson and Parmigiani (2005,
Genome Biology 6:R88, <doi:10.1186/gb-2005-6-10-r88>), finds such pairs
with three correlations for each pair: over all samples (rho), within
class 0 (rho0) and within class 1 (rho1).

- **Gap/substitution** (Equation 1): `S = |rho0 + rho1 - alpha * rho|`,
  with Pearson correlations and `alpha = 1.5`. It is large when the two
  classes form two parallel clouds side by side.
- **On/off** (Equation 2): `S = |rho1 - rho0|`, with Spearman
  correlations. It is large when the genes move together in one class
  and against each other in the other.

Use it on a normalized expression matrix with two classes of samples and
at least a few samples in each class (the paper’s data sets have 7 to 47
per class). It scores every pair, so its cost grows with the square of
the number of genes; 3,000 genes take seconds. The authors’ own R
package of this name is lost. This one is written from the paper’s text.

## Install

``` r
# install.packages("remotes")
remotes::install_github("jeonglab-bcm/fossil/PMC1257471/package")
```

``` r
library(corscor)
packageVersion("corscor")
#> [1] '0.1.0'
```

## The example data

The package ships a small synthetic data set: 24 samples (12 normal, 12
tumour) and 10 genes. Two pairs are planted in it. Its README
(`example_path("README.md")`) says how it is built.

``` r
x <- as.matrix(read.csv(example_path("example_expression.csv"), row.names = 1))
y <- read.csv(example_path("example_classes.csv"))$class
dim(x)          # samples in rows, genes in columns
#> [1] 24 10
table(y)
#> y
#> normal tumour 
#>     12     12
```

## Gap/substitution pairs

``` r
gap <- corscor(x, y, type = "gap")
gap
#> CorScor, gap/substitution scores (pearson correlation, alpha = 1.5): 10 genes, 45 pairs, 12 + 12 samples
#>  rank gene1 gene2 name1 name2     score         rho         rho0       rho1
#>     1     2     6  gapA  gapB 1.8750000 -0.05000000  0.900000000  0.9000000
#>     2     2     4  gapA   onA 0.7823621  0.05472926 -0.374971114 -0.3252971
#>     3     2    10  gapA    n6 0.7228366 -0.14516075 -0.003111119  0.5082066
#>     4     6    10  gapB    n6 0.4040335  0.35666509 -0.204848776  0.3358130
#>     5     1     2    n1  gapA 0.3440624 -0.04525395  0.080522737 -0.4924661
```

`gapA` and `gapB` come first, far ahead of the next pair. Neither gene
separates the classes well alone; together they do:

``` r
plot_pair(x, y, "gapA", "gapB")
```

![](TUTORIAL_files/figure-gfm/pair-gap-1.png)<!-- -->

Red circles are class 0 (normal), blue triangles class 1 (tumour). The
dashed lines are the first principal component of each class. The strips
along the axes show each gene alone.

## On/off pairs

``` r
onoff <- corscor(x, y, type = "onoff")
top_pairs(onoff, 3)
#>   rank gene1 gene2 name1 name2     score         rho      rho0       rho1
#> 1    1     4     9   onA   onB 1.9160839  0.00000000 0.9580420 -0.9580420
#> 2    2     2     7  gapA    n4 0.8671329 -0.01826087 0.4615385 -0.4055944
#> 3    3     2     3  gapA    n2 0.8391608  0.09826087 0.5104895 -0.3286713
```

``` r
plot_pair(x, y, "onA", "onB")
```

![](TUTORIAL_files/figure-gfm/pair-onoff-1.png)<!-- -->

## Compare with the expected output

The expected scores of the two planted pairs follow from how the example
was built, not from this package (`scripts/make_example_data.R` in the
package source).

``` r
expected <- read.csv(example_path("expected_scores.csv"))
expected
#>    type gene1 gene2   rho     rho0      rho1    score
#> 1   gap  gapA  gapB -0.05 0.900000  0.900000 1.875000
#> 2 onoff   onA   onB    NA 0.958042 -0.958042 1.916084
ours <- c(top_pairs(gap, 1)$score, top_pairs(onoff, 1)$score)
data.frame(type = expected$type, expected = expected$score, ours = ours,
           equal = abs(ours - expected$score) < 1e-9)
#>    type expected     ours equal
#> 1   gap 1.875000 1.875000  TRUE
#> 2 onoff 1.916084 1.916084  TRUE
```

## Is a score more than chance?

The paper scrambles the class labels, scores every pair again, sorts the
scores, and averages them within rank over the permutations. That gives
the scores to expect with no joint differential expression.
`exceedance()` then counts the observed pairs beyond chosen quantiles of
this null distribution, as in the paper’s Table 3. Level 0 is the
largest null score.

``` r
null <- corscor_null(x, y, type = "gap", B = 100, seed = 1)
exceedance(pair_scores(x, y, "gap"), null, levels = c(0, 0.05, 0.2))
#>   level threshold  n expected    ratio
#> 1  0.00 0.4098475  3     0.00       NA
#> 2  0.05 0.2935233  7     2.25 3.111111
#> 3  0.20 0.1946244 12     9.00 1.333333
tail_p(top_pairs(gap, 3)$score, null)   # share of null scores above each of the top three
#> [1] 0 0 0
```

The planted pair, at 1.875, lies far beyond the largest null score
(0.41). Two noise pairs that involve `gapA` pass it as well, by much
less. With 45 pairs only, the example is far too small for the small
levels the paper uses (down to one in a million among 2 to 3.5 million
pairs).

## The heat map

The paper also draws the scores among the genes of the top pairs, white
for high scores:

``` r
h <- plot_heatmap(gap, n = 6)
```

![](TUTORIAL_files/figure-gfm/heatmap-1.png)<!-- -->

``` r
colnames(x)[h$genes]
#> [1] "gapA" "onA"  "gapB" "n6"   "n1"   "onB"
```

## The comparison method

The paper compares CorScor with logistic regression on each pair
(Equations 4 and 5). `predictive_scores()` computes those scores; the
fits follow `stats::glm`.

``` r
p <- predictive_scores(x, y, "gap")
ij <- pair_index(ncol(x))
head(data.frame(gene1 = colnames(x)[ij[, 1]], gene2 = colnames(x)[ij[, 2]], corscor = pair_scores(x, y, "gap"),
                logistic = p)[order(-p), ], 3)
#>    gene1 gene2   corscor logistic
#> 12  gapA  gapB 1.8750000 8.946808
#> 5   gapA   onA 0.7823621 7.793818
#> 38  gapA    n6 0.7228366 5.727661
```

The planted pair is first by both scores here. On the paper’s data the
two scores agree only moderately (the paper reports correlations of 0.29
to 0.54 between them), and the logistic regressions take far longer.

## On your own data

- `x`: a numeric matrix, samples in rows and genes in columns, already
  normalized. `standardize_arrays()` gives each sample mean 0 and
  variance 1 across genes, as the paper does for the colon data.
- `y`: one label per sample, exactly two classes, at least 3 samples in
  each.
- Missing values are refused; impute or drop them first. A gene that
  does not vary gets `NA` scores.
- Start with `corscor()` and `top_pairs()`, look at the top pairs with
  `plot_pair()`, and use `corscor_null()` with `exceedance()` to see how
  many pairs go beyond chance.

Limits: a top pair is a candidate, not a test result; the null
distribution says how many pairs exceed chance, not which. With few
samples per class the correlations are unstable, most of all Spearman’s:
with 7 samples the BRCA1 data of the paper give on/off scores of 0.93 at
the null’s 95% point. The score looks at pairs only, and its memory use
is three p by p matrices.

## Citation

Dettling M, Gabrielson E, Parmigiani G. Searching for differentially
expressed gene combinations. Genome Biology 2005, 6:R88.
<doi:10.1186/gb-2005-6-10-r88>
