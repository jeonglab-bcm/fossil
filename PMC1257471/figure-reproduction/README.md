# PMC1257471 figure reproduction

Dettling, Gabrielson and Parmigiani (2005), every table, figure and number with computed results:
Tables 1 to 3, Figs 2 to 7, the statements of the text and Additional data file 3, from the R package
`corscor` ([`../package`](../package)), which is the paper's lost package written again from its text.
The paper is CC BY 2.0; `published/` holds its figures for comparison (see [`../README.md`](../README.md)).

## Results

<!-- full table from ../results.json (check_results.py --markdown); do not edit by hand -->
<!--RESULTS-TABLE-->
6 exact, 19 agrees, 10 partly, 2 differs, 4 not attempted; 11 open causes.

| Item | Verdict | Measure | Why |
| --- | --- | --- | --- |
| Fig. 1, the two kinds of gene pairs (artificial examples) | not attempted | not attempted | Two drawings of made-up points that explain the gap/substitution and the on/off case; the paper gives no data or rule for them. The package's simulate_pairs() makes such pairs. |
| Table 1, colon: correlations and score of the three best gap/substitution pairs | exact | 12 of 12 fields as printed |  |
| Table 1, BRCA1: correlations and score of the three best gap/substitution pairs | agrees | 12 of 12 fields as printed | Assumed: BRCA1 data: the 3,226 released ratios of Hedenfalk et al., clones with the same name averaged and unnamed clones averaged by gene symbol, which gives the paper's 2,654 genes; no log, no standardization |
| Table 2, colon: correlations and score of the three best on/off pairs | exact | 9 of 9 fields as printed |  |
| Table 2, BRCA1: correlations and score of the three best on/off pairs | agrees | 9 of 9 fields as printed | Assumed: BRCA1 data: the 3,226 released ratios of Hedenfalk et al., clones with the same name averaged and unnamed clones averaged by gene symbol, which gives the paper's 2,654 genes; no log, no standardization |
| Fig. 2, colon: the three best gap/substitution pairs | exact | 9 of 9 fields as printed |  |
| Fig. 2, BRCA1: the three best gap/substitution pairs | partly | 8 of 9 fields as printed | All 66 samples of the three panels are at the published positions and five of the six dashed lines have the published slope. The line of the BRCA1 carriers in pair 3 does not: the published line has slope -0.988 and ours, the first principal component of the same seven points, -1.027. Both pass through the class mean. The paper's line is not the principal component of the points it is drawn on, and we did not find what it is. |
| Fig. 4, colon: the three best on/off pairs | exact | 9 of 9 fields as printed |  |
| Fig. 4, BRCA1: the three best on/off pairs | agrees | 9 of 9 fields as printed | Assumed: BRCA1 data: the 3,226 released ratios of Hedenfalk et al., clones with the same name averaged and unnamed clones averaged by gene symbol, which gives the paper's 2,654 genes; no log, no standardization; Scatterplots: the second gene of a pair goes on the horizontal axis; for BRCA1 gap/substitution pair 2 and BRCA1 on/off pair 1 the published panel has the other order and ours follows it |
| Fig. 3, colon: heat map of the gap/substitution scores of 50 genes | agrees | 3 of 3 fields as printed | Assumed: Heat maps: the first 50 genes of the best pairs; rows ordered by average-linkage clustering on sqrt(2(1 - r)), r the correlation between rows of the score matrix with 0.5 on the diagonal, in hclust's order; grey = 0.1 + 0.9 x score / largest score |
| Fig. 3, BRCA1: heat map of the gap/substitution scores of 50 genes | agrees | 3 of 3 fields as printed | Assumed: BRCA1 data: the 3,226 released ratios of Hedenfalk et al., clones with the same name averaged and unnamed clones averaged by gene symbol, which gives the paper's 2,654 genes; no log, no standardization; Heat maps: the first 50 genes of the best pairs; rows ordered by average-linkage clustering on sqrt(2(1 - r)), r the correlation between rows of the score matrix with 0.5 on the diagonal, in hclust's order; grey = 0.1 + 0.9 x score / largest score |
| Text, the group of six genes at positions 39 to 45 of the colon heat map | agrees | 7 of 7 fields as printed, 1 paper errors | Assumed: Heat maps: the first 50 genes of the best pairs; rows ordered by average-linkage clustering on sqrt(2(1 - r)), r the correlation between rows of the score matrix with 0.5 on the diagonal, in hclust's order; grey = 0.1 + 0.9 x score / largest score |
| Fig. 5, colon gap/substitution: tail of the null distribution, dashed lines and tail.p | partly | 7 of 16 fields as printed, 3 more within noise | Our null distribution is close to the paper's but not the same: the scores of the real pairs are the paper's (Tables 1 and 2 and the dashed lines come back as printed), so the gap is in the permutations. The three dashed lines and tail.p values are as printed. The published histogram starts at 0.301 and ours at 0.303, and the published first bar is higher (44,145 against 41,187): the same gap as in Table 3's column for this score. |
| Table 3, colon gap/substitution: pairs beyond the null quantiles, observed over expected | partly | 0 of 9 fields as printed, 5 more within noise | Our null distribution is close to the paper's but not the same: the scores of the real pairs are the paper's (Tables 1 and 2 and the dashed lines come back as printed), so the gap is in the permutations. For the colon gap/substitution score we count more pairs than the paper beyond three of the five quantiles (28,767 against 22,701 at 1e-3) and fewer beyond two, and no reading of the permutation scheme or of the data preparation that we tried gives the printed column. Five of the nine values pass the noise band, which is the range of our three seeds added to the tolerance, although at 1e-6 all three seeds are above the paper. |
| Fig. 5, colon on/off: tail of the null distribution, dashed lines and tail.p | partly | 3 of 27 fields as printed, 5 more within noise | Our null distribution is close to the paper's but not the same: the scores of the real pairs are the paper's (Tables 1 and 2 and the dashed lines come back as printed), so the gap is in the permutations. The dashed lines are as printed. The three tail.p values are not: the paper prints 2.5e-07, 7.5e-07 and 2e-06, which are 1, 3 and 8 parts of 4,000,000 (the square of 2,000 genes); ours are 1, 3 and 6 null scores of the 1,999,000 pairs. Divided by 4,000,000 the first two of ours would be the printed ones. Most bars are 2 to 10% lower than published. |
| Table 3, colon on/off: pairs beyond the null quantiles, observed over expected | partly | 3 of 9 fields as printed | Our null distribution is close to the paper's but not the same: the scores of the real pairs are the paper's (Tables 1 and 2 and the dashed lines come back as printed), so the gap is in the permutations. For the colon on/off score two counts are as printed (0 and 1) and three are above the paper's (18, 202 and 2,095 against 11, 167 and 1,924). A null pooled over permutations gives four of the five printed counts, and labels drawn freely three, but neither gives the gap/substitution column, so the paper's scheme is not identified. |
| Fig. 5, BRCA1 gap/substitution: tail of the null distribution, dashed lines and tail.p | agrees | 7 of 20 fields as printed, 13 more within noise | Assumed: BRCA1 data: the 3,226 released ratios of Hedenfalk et al., clones with the same name averaged and unnamed clones averaged by gene symbol, which gives the paper's 2,654 genes; no log, no standardization |
| Table 3, BRCA1 gap/substitution: pairs beyond the null quantiles, observed over expected | agrees | 5 of 9 fields as printed, 4 more within noise | Assumed: BRCA1 data: the 3,226 released ratios of Hedenfalk et al., clones with the same name averaged and unnamed clones averaged by gene symbol, which gives the paper's 2,654 genes; no log, no standardization |
| Fig. 5, BRCA1 on/off: tail of the null distribution, dashed lines and tail.p | partly | 8 of 29 fields as printed | Our null distribution is close to the paper's but not the same: the scores of the real pairs are the paper's (Tables 1 and 2 and the dashed lines come back as printed), so the gap is in the permutations. The dashed lines and tail.p values are as printed. The published histogram starts at 0.926 and ours at 0.931; the first bar of ours is 12% lower than published and most others are 2 to 8% higher. |
| Table 3, BRCA1 on/off: pairs beyond the null quantiles, observed over expected | partly | 2 of 9 fields as printed, 3 more within noise | Our null distribution is close to the paper's but not the same: the scores of the real pairs are the paper's (Tables 1 and 2 and the dashed lines come back as printed), so the gap is in the permutations. For the BRCA1 on/off score one count is as printed, one is inside the spread of our seeds, and three are below the paper's (3, 541 and 4,668 against 4, 584 and 5,063). |
| Fig. 6, colon gap/substitution: CorScor against predictive modelling | agrees | 3 of 3 fields as printed | Assumed: Predictive scores: logistic regressions as stats::glm of R 2.1.1 fits them (25 iterations at most, eta cut at -log(eps) = 36.04 in the logit link); fits that do not converge are kept |
| Fig. 6, colon on/off: CorScor against predictive modelling | agrees | 3 of 3 fields as printed | Assumed: Predictive scores: logistic regressions as stats::glm of R 2.1.1 fits them (25 iterations at most, eta cut at -log(eps) = 36.04 in the logit link); fits that do not converge are kept |
| Fig. 6, BRCA1 gap/substitution: CorScor against predictive modelling | partly | 2 of 3 fields as printed | The correlation and the largest CorScor score are as printed. The vertical axis of the published panel ends at 12.71; our largest predictive score is 12.807 (genes 1462 and 2431) and our second largest 12.711 (from experiments/glm_link.txt, which was run with the link cut at 30; the largest score is the same under both links). The published axis ends at our second pair: one pair of ours scores higher than any of the paper's, and we did not find why. |
| Fig. 6, BRCA1 on/off: CorScor against predictive modelling | agrees | 2 of 2 fields as printed | Assumed: BRCA1 data: the 3,226 released ratios of Hedenfalk et al., clones with the same name averaged and unnamed clones averaged by gene symbol, which gives the paper's 2,654 genes; no log, no standardization; Predictive scores: logistic regressions as stats::glm of R 2.1.1 fits them (25 iterations at most, eta cut at -log(eps) = 36.04 in the logit link); fits that do not converge are kept |
| Text, correlations of CorScor with the predictive scores (0.39, 0.54, 0.30, 0.29) | agrees | 4 of 4 fields as printed | Assumed: BRCA1 data: the 3,226 released ratios of Hedenfalk et al., clones with the same name averaged and unnamed clones averaged by gene symbol, which gives the paper's 2,654 genes; no log, no standardization; Predictive scores: logistic regressions as stats::glm of R 2.1.1 fits them (25 iterations at most, eta cut at -log(eps) = 36.04 in the logit link); fits that do not converge are kept |
| Fig. 7, simulation of the gap/substitution case: area under the ROC curves | agrees | 6 of 10 fields as printed, 4 more within noise | Assumed: Simulation: 22 + 40 samples, 100 pairs per level, bivariate normal with unit variances; gap/substitution: correlation 0.6 in both classes, class 1 moved by +level and class 0 by -level standard deviations, in opposite directions on the two genes, levels 1/10 to 5/10; on/off: correlations +level and -level in the two classes, no shift; seed 1 for the value, seeds 1 to 20 for the noise |
| Fig. 7, simulation of the on/off case: area under the ROC curves | agrees | 2 of 10 fields as printed, 8 more within noise | Assumed: Simulation: 22 + 40 samples, 100 pairs per level, bivariate normal with unit variances; gap/substitution: correlation 0.6 in both classes, class 1 moved by +level and class 0 by -level standard deviations, in opposite directions on the two genes, levels 1/10 to 5/10; on/off: correlations +level and -level in the two classes, no shift; seed 1 for the value, seeds 1 to 20 for the noise |
| Text, CorScor takes seconds and predictive modelling far longer | exact | 6 of 6 fields as printed |  |
| Text, the BRCA1 null scores are higher because of sample size (data not shown) | exact | 4 of 4 fields as printed |  |
| The paper's numbers against each other (scores from correlations, ratios from counts) | differs | 27 of 28 values of Tables 1 to 3 follow from the paper's own numbers: not Table 3, brca1 gap at 1e-3: 12488 / 3520.5 = 3.547, printed 3.6e0 | 27 of 28 printed values follow from the paper's other printed values. One does not: Table 3, BRCA1 gap/substitution at 1e-3, 12,488 pairs over 3,520.5 expected is 3.547, and the paper prints 3.6. |
| Additional file 3 (Golub), the 12 best gap/substitution pairs and their scores | agrees | 24 of 24 fields as printed | Assumed: Golub data: the first author's own prepared file (leukemia.rda: 72 x 3,571, thresholded, filtered, log10, standardized), found on a public mirror of his data sets; the gene numbers of the additional file are its columns |
| Additional file 3 (Golub), gap/substitution: pairs beyond the null quantiles | partly | 0 of 9 fields as printed, 3 more within noise | Our null distribution is close to the paper's but not the same: the scores of the real pairs are the paper's (the 12 best pairs and their scores come back as printed), so the gap is in the permutations. Two of the five counts are inside the spread of our two seeds; beyond the 1e-3 quantile we count 133,242 pairs against 106,948. |
| Additional file 3 (Golub), the 12 best on/off pairs and their scores | partly | 12 of 24 fields as printed | The 12 published pairs have the printed scores in our run, all 12 to two decimals. But they are not our 12 best: 33 pairs score higher than the published first pair in ours (our best: 1.51, genes 1000 and 2399), and the published pairs have ranks 34 to 204. The genes of our 8 best pairs all have many floor values (20 to 71 of 72 samples, so tied ranks); the other pairs above the published ones were not checked. The paper's search left such pairs out or ranked them otherwise, and we did not find the rule. |
| Additional file 3 (Golub), on/off: pairs beyond the null quantiles | differs | 0 of 9 fields as printed | All five counts of ours are above the paper's (179 against 136 beyond the largest null score, 32,540 against 30,017 at 1e-3). It follows from the on/off scores themselves: our run has high-scoring pairs that the paper's list does not have, the best of them of genes with many tied floor values (see the pairs). |
| Additional file 1 (Armstrong leukemia, ALL against AML): best pairs and permutation table | not attempted | not attempted | The additional file says the data have 6,177 genes 'after our normalization' and gives no rule. The public data have 12,582 and 12,600 probe sets. Thresholds (floors 1 to 100, ceilings 16,000 or 45,000) with fold and difference filters (fold 3 to 10, difference 100 to 1,000), on all samples or on the two classes, give 5,888 to 11,628 genes, never 6,177. The gene numbers of the file's pictures and its table cannot be matched to genes without the paper's gene list, so nothing could be compared. |
| Additional file 2 (Bhattacharjee lung, carcinoid against normal): best pairs and permutation table | not attempted | not attempted | The additional file says the data have 3,171 genes 'after our normalization' and gives no rule. The public data have 12,582 and 12,600 probe sets. Thresholds (floors 1 to 100, ceilings 16,000 or 45,000) with fold and difference filters (fold 3 to 10, difference 100 to 1,000), on all samples or on the two classes, give 303 to 8,486 genes, never 3,171. The gene numbers of the file's pictures and its table cannot be matched to genes without the paper's gene list, so nothing could be compared. |
| Additional file 4 (Gruvberger breast, ER negative against positive): best pairs and permutation table | not attempted | not attempted | The data file of Gruvberger et al. (ER_data.txt on research.nhgri.nih.gov) is gone from its site. The Wayback Machine lists a capture of 2004, but it answered our two download tries with HTTP 429 on 2026-12-30 and we did not work around the block. Someone with access to the capture can add this file to fetch_inputs.sh and run the same steps as for the Golub data. |
| Check: the package's logistic-regression scores against stats::glm | agrees | 4400 of 4400 logistic-regression scores equal stats::glm to 6 digits (a sample of pairs and the 100 most extreme of each data set and score) |  |
| Check: our colon matrix against the first author's own prepared file | agrees | our colon matrix equals the first author's own prepared file: largest difference 7.6e-07 over 62 x 2000 values, classes equal |  |
| Check: the package's matrix-product scores against stats::cor, all pairs | agrees | 4 of 4 runs (2 data sets, 2 scores): the matrix-product scores of all 5,519,531 pairs equal the scores from stats::cor within 1e-9 |  |
| The method as the R package corscor (R CMD check, tests, tutorial) | agrees | R package corscor: R CMD check OK; tests 60 passed, 0 failed, 0 skipped; tutorial rendering equals the committed TUTORIAL.md (figures by name) |  |

For a person to decide:

- fig2.brca1: claims hold (c1) but the cause of the gap is open; a person decides
- fig5.colon_gap: claims hold (c3) but the cause of the gap is open; a person decides
- table3.colon_gap: claims hold (c3) but the cause of the gap is open; a person decides
- fig5.colon_onoff: claims hold (c3) but the cause of the gap is open; a person decides
- table3.colon_onoff: claims hold (c3) but the cause of the gap is open; a person decides
- fig5.brca1_onoff: claims hold (c3) but the cause of the gap is open; a person decides
- table3.brca1_onoff: claims hold (c3) but the cause of the gap is open; a person decides
- fig6.brca1_gap: claims hold (c5) but the cause of the gap is open; a person decides
<!--/RESULTS-TABLE-->

<!-- from results_notes.json, numbers filled from the outputs (update_readmes.py); do not edit by hand -->
<!--RESULTS-PROSE-->
The paper's conclusions on our run (holds: 8; holds in part: 1; does not hold: 0). Same signs in the best gap/substitution pairs and opposite signs in the best on/off pairs: yes, in all 12 pairs. More pairs than chance: yes; observed over expected is above 1 at every quantile for the three columns where the paper has it above 1, and for colon on/off it is 0.50 to 1.05 (paper 0.50 to 0.96). Sample size explains the higher BRCA1 null: yes; the colon data cut to 15 + 7 samples have a 95% point of 0.52 against BRCA1's 0.55 (gap/substitution) and 0.91 against 0.93 (on/off). CorScor and predictive modelling find different pairs: yes; correlations 0.39, 0.54, 0.30 and 0.29. Logistic regression is ahead only at slight shifts: yes. CorScor is far faster: yes, by a factor above 10 even against compiled logistic regressions. The group of six genes in the heat map: yes, rows 39 to 44 (the text says 39 to 45). The additional data sets: in part; the Golub data show it, files 1, 2 and 4 were not run. In one line: the main claim, that the two correlation scores find gene pairs with joint differential expression far beyond chance in seconds, holds on our run; the conclusion about the four additional data sets holds in part, because only one of them could be run (two have an undocumented gene filter, one has data we could not download).
<!--/RESULTS-PROSE-->

## What the code does, against the paper

| Step | The paper | This pipeline |
| --- | --- | --- |
| Colon data | 2,000 genes, 62 tissues (Alon et al.), log10, each array standardized | The same, from the Princeton page; equal to the first author's own prepared file within 1e-6 |
| BRCA1 data | 2,654 genes, 22 tumours (Hedenfalk et al.); no rule given | The 3,226 released ratios, clones averaged by name and unnamed clones by gene symbol: 2,654 genes (found by search) |
| Gap/substitution score | \|ρ0 + ρ1 - 1.5ρ\|, Pearson | The same, for all pairs, by matrix products; checked against `stats::cor` for every pair |
| On/off score | \|ρ1 - ρ0\|, Spearman | The same |
| Permutation null | 100 label permutations, sorted scores averaged within rank | The same, class sizes kept, seeds 1 to 3, and 1 and 2 for the Golub data (seed and class sizes are our choice) |
| Table 3 | Pairs beyond the null's maximum and its 1e-6 to 1e-3 quantiles; observed over expected | The same, R's default quantile rule |
| Heat map | 50 genes of the best pairs, 'a hierarchical clustering' | Average linkage on sqrt(2(1 - r)) between rows of the score matrix (found by search) |
| Predictive scores | Logistic regressions, Equations (4) and (5), in R | The same in C, fitted as `glm` of R 2.1.1 fits them; checked against `stats::glm` |
| Simulation | 22 + 40 samples, 100 pairs, five levels; formulas lost from the text | Levels 1/10 to 5/10; gap/substitution shift on both classes (found by search); 20 seeds |
| Additional files | Four more data sets | File 3 (Golub) only; see Limits |

The values of the published figures are read from the vector drawings of the article's PDF by
`pipeline/extract_published.py` (points, lines, bars, grey cells and curves), so the comparison is of
numbers, not of pixels.

## Layout

| Path | Content |
| --- | --- |
| `main.nf`, `nextflow.config` | The pipeline |
| `requirements.txt` | Pinned Python packages |
| `results_notes.json` | Labels, assumptions, causes and the paper's claims, written by hand |
| `pipeline/` | The steps: `fetch_inputs.sh`, `extract_published.py`, `prepare_data.R`, `run_corscor.R`, `predictive.R`, `simulation.R`, `sample_size.R`, `checks.R`, `compare.py`, `build_results.py`, `build_page.py`, `check_reproduction.py`; `paper_values.json` holds the printed values, typed by hand; `annotation/` the gene symbol tables |
| `published/` | Figs 2 to 7 of the paper, rendered from its PDF by `pipeline/make_published.py` |
| `output/` | The committed outputs of the run: one JSON per step, `comparison.json`, `fig*_ours.png`, `fig*_overlay.png` |
| `experiments/` | One-off tests behind the causes in `results.json`, with their outputs; not part of the run |

## Run

From the repository root, in the repository's CI image
(`ghcr.io/jeonglab-bcm/fossil-ci@sha256:6a087f7cba05f4cb7b5e2a9f4ffe978ebb11e6dc9e9618ca0ce828eb4f1460fb`:
Ubuntu 24.04, R 4.3.3, Python 3.12, Java 21, Nextflow 26.04.3):

```bash
pip install -r PMC1257471/figure-reproduction/requirements.txt
```

```bash
Rscript -e 'install.packages(c("jsonlite", "testthat", "knitr", "rmarkdown"))'
```

```bash
nextflow run PMC1257471/figure-reproduction/main.nf --outdir results
```

Everything is recomputed on every run; nothing is skipped in CI
(`.github/workflows/reproduce-pmc1257471.yml`). The run takes about 7 minutes on 4 cores.

## Pipeline steps

1. `FETCH`: download the article's PDF and the data, and check their SHA-256.
2. `PUBLISHED`: read every plotted value of Figs 2 to 7 from the PDF.
3. `INSTALL`: install `corscor` from `../package` into the run's own library.
4. `PREPARE`: the colon, BRCA1 and Golub matrices, `datasets.json`.
5. `CORSCOR`: all pairs, best pairs, heat map and permutation nulls of each data set.
6. `PREDICTIVE`: the logistic-regression scores of all pairs (colon and BRCA1).
7. `SIMULATION`: the 20 simulations behind Fig. 7.
8. `EXTRA`: the colon data cut to BRCA1's size; the scores against `stats::cor`.
9. `COMPARE`: the comparison with the paper, the renders and the overlays.
10. `PACKAGE`: `R CMD check`, the tests and the tutorial.
11. `RESULTS`, `PAGE`: `results.json` with computed verdicts; the results page and `report.md`.
12. `CHECK`: `check_results.py`, the verdicts against the committed `../results.json`, and
    `compare_runs.py` against the committed `output/`.

## Limits

<!-- from results_notes.json, numbers filled from the outputs (update_readmes.py); do not edit by hand -->
<!--RESULTS-LIMITS-->
- **The permutation null is ours, not the paper's.** 100 permutations with class sizes kept, seeds 1 to 3 (1 and 2 for the Golub data), R's default quantile rule. The paper gives none of the three. Three of Table 3's four columns differ from ours by more than the seeds do, and no variant in `experiments/` (labels drawn freely, pooled null, 10 or 1,000 permutations, other data preparations, the other correlation) gives all of them.
- **BRCA1's 2,654 genes were found by search.** The rule (clones averaged by name, unnamed clones by gene symbol, on the released ratios) gives the count and every value of Tables 1 and 2; the paper does not state it.
- **Gene symbols are not compared.** The symbols on the published axes are of 2005. Ours come from `pipeline/annotation/` (GenBank accession or clone id to current symbol) and are used only to find the heat map's rows by name; the pictures keep the published labels.
- **Two scatter panels have the axes exchanged** against our rule (BRCA1 gap/substitution pair 2 and on/off pair 1); ours follow the published panel.
- **The heat map's clustering was found by search** over 432 variants; average linkage on 1 - r, the usual choice, gives the BRCA1 order and only 26 of 50 colon rows.
- **Predictive scores of fits that do not converge are kept**, as glm returns them. 633 BRCA1 on/off pairs have such fits and scores outside the possible range; without them the correlation would be 0.47, not the printed 0.29. The printed value comes back with them, and to two decimals only with the link of R 2.1.1.
- **Fig. 6's density is not compared cell by cell**: the published grey scale and smoothing are not given.
- **Fig. 7 is one random draw in the paper.** We compare areas under the curves inside the spread of 20 seeds. The direction of the gap/substitution shift (both classes, opposite signs on the two genes) was found by search against the published curves.
- **Timing** is of the machine of the run and is not compared between runs. The paper's two weeks for predictive modelling were interpreted R in 2005; our logistic regressions are C and take seconds.
- **Additional data files.** Only file 3 (Golub) was run, on the first author's own prepared file. Its on/off list does not come back (33 other pairs score higher in ours; the best of them are of genes with many tied floor values). Its nulls use seeds 1 and 2. Files 1 and 2 need a gene filter the paper does not give; file 4 needs a data file that we could not download (Wayback Machine, HTTP 429 on 2026-12-30).
- **Renders.** `fig*_ours.png` and the overlays are drawn with Pillow on a copy of the published figure; frames, axes, titles and gene labels are the published ones. In the overlays our marks are green on the published picture.
- **Platform.** The committed outputs come from aarch64 Linux. CI runs on x86-64 and compares its run with them: on 2026-12-30 every number of the x86-64 run was within 1e-9 of the aarch64 one and every picture equal pixel for pixel (`compare_runs.py`); only the measured seconds differ and they are left out of the check. The first CI run found one difference, a rank correlation of Fig. 6 (for information only) whose sort ordered ties by machine; it now uses mean ranks.
<!--/RESULTS-LIMITS-->
