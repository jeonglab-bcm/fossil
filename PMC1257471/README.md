# PMC1257471: Searching for differentially expressed gene combinations (Dettling et al. 2005)

Dettling M, Gabrielson E, Parmigiani G. Searching for differentially expressed gene combinations.
*Genome Biol* 6(10):R88 (2005). [doi:10.1186/gb-2005-6-10-r88](https://doi.org/10.1186/gb-2005-6-10-r88),
[PMC1257471](https://pmc.ncbi.nlm.nih.gov/articles/PMC1257471/).

The paper is © 2005 Dettling et al., licensee BioMed Central Ltd, published under the
[Creative Commons Attribution License 2.0](https://creativecommons.org/licenses/by/2.0). This folder
does not contain the paper, its full text or its additional data files; `figure-reproduction/published/`
holds Figs 2 to 7 (rendered from the article's PDF at 300 dpi, unchanged) for comparison, under that
licence and with this attribution.

The paper scores every pair of genes for joint differential expression: two genes that separate two
phenotypes together but not one at a time. The gap/substitution score is |ρ0 + ρ1 - 1.5ρ| with Pearson
correlations within the classes and overall; the on/off score is |ρ1 - ρ0| with Spearman correlations.
A permutation null says how many pairs score beyond chance, and logistic regressions give a slower
score to compare with. The authors released the method as the R package `corscor` on a page of ETH
Zurich (stat.ethz.ch/~dettling/jde.html) that no longer exists. No copy was found on 2026-12-30: not on
CRAN or its archive, Bioconductor, GitHub, R-Forge or the authors' current pages, and the Wayback
Machine's capture of the page lists `corscor_1.0-2.tar.gz` without having the file. We wrote the method
again from the paper's text as the R package [`package/`](package/) (`corscor`) and reran every step on
the public data.

| Folder | Content |
| --- | --- |
| [`figure-reproduction/`](figure-reproduction/) | The Nextflow pipeline: inputs, the values read from the article's vector figures, Tables 1 to 3, Figs 2 to 7, the statements of the text, Additional data file 3, and the check against the committed outputs. |
| [`package/`](package/) | `corscor`, the method as an installable R package, with example data, tests and a [tutorial](package/tutorial/TUTORIAL.md). |
| [`results.json`](results.json) | Every figure, table and claim of the paper, with our values and computed verdicts. |
| [`session/`](session/) | The ledger of the session that made this reproduction. |

Results page: <https://jeonglab-bcm.github.io/fossil/PMC1257471/>

Install the package: `remotes::install_github("jeonglab-bcm/fossil/PMC1257471/package")`.

## Results

<!-- summary and table from results.json (check_results.py --markdown); do not edit by hand -->
<!--RESULTS-SUMMARY-->
6 exact, 19 agrees, 10 partly, 2 differs, 4 not attempted; 11 open causes.

| Item | Verdict | Measure |
| --- | --- | --- |
| Fig. 1, the two kinds of gene pairs (artificial examples) | not attempted | not attempted |
| Table 1, colon: correlations and score of the three best gap/substitution pairs | exact | 12 of 12 fields as printed |
| Table 1, BRCA1: correlations and score of the three best gap/substitution pairs | agrees | 12 of 12 fields as printed |
| Table 2, colon: correlations and score of the three best on/off pairs | exact | 9 of 9 fields as printed |
| Table 2, BRCA1: correlations and score of the three best on/off pairs | agrees | 9 of 9 fields as printed |
| Fig. 2, colon: the three best gap/substitution pairs | exact | 9 of 9 fields as printed |
| Fig. 2, BRCA1: the three best gap/substitution pairs | partly | 8 of 9 fields as printed |
| Fig. 4, colon: the three best on/off pairs | exact | 9 of 9 fields as printed |
| Fig. 4, BRCA1: the three best on/off pairs | agrees | 9 of 9 fields as printed |
| Fig. 3, colon: heat map of the gap/substitution scores of 50 genes | agrees | 3 of 3 fields as printed |
| Fig. 3, BRCA1: heat map of the gap/substitution scores of 50 genes | agrees | 3 of 3 fields as printed |
| Text, the group of six genes at positions 39 to 45 of the colon heat map | agrees | 7 of 7 fields as printed, 1 paper errors |
| Fig. 5, colon gap/substitution: tail of the null distribution, dashed lines and tail.p | partly | 7 of 16 fields as printed, 3 more within noise |
| Table 3, colon gap/substitution: pairs beyond the null quantiles, observed over expected | partly | 0 of 9 fields as printed, 5 more within noise |
| Fig. 5, colon on/off: tail of the null distribution, dashed lines and tail.p | partly | 3 of 27 fields as printed, 5 more within noise |
| Table 3, colon on/off: pairs beyond the null quantiles, observed over expected | partly | 3 of 9 fields as printed |
| Fig. 5, BRCA1 gap/substitution: tail of the null distribution, dashed lines and tail.p | agrees | 7 of 20 fields as printed, 13 more within noise |
| Table 3, BRCA1 gap/substitution: pairs beyond the null quantiles, observed over expected | agrees | 5 of 9 fields as printed, 4 more within noise |
| Fig. 5, BRCA1 on/off: tail of the null distribution, dashed lines and tail.p | partly | 8 of 29 fields as printed |
| Table 3, BRCA1 on/off: pairs beyond the null quantiles, observed over expected | partly | 2 of 9 fields as printed, 3 more within noise |
| Fig. 6, colon gap/substitution: CorScor against predictive modelling | agrees | 3 of 3 fields as printed |
| Fig. 6, colon on/off: CorScor against predictive modelling | agrees | 3 of 3 fields as printed |
| Fig. 6, BRCA1 gap/substitution: CorScor against predictive modelling | partly | 2 of 3 fields as printed |
| Fig. 6, BRCA1 on/off: CorScor against predictive modelling | agrees | 2 of 2 fields as printed |
| Text, correlations of CorScor with the predictive scores (0.39, 0.54, 0.30, 0.29) | agrees | 4 of 4 fields as printed |
| Fig. 7, simulation of the gap/substitution case: area under the ROC curves | agrees | 6 of 10 fields as printed, 4 more within noise |
| Fig. 7, simulation of the on/off case: area under the ROC curves | agrees | 2 of 10 fields as printed, 8 more within noise |
| Text, CorScor takes seconds and predictive modelling far longer | exact | 6 of 6 fields as printed |
| Text, the BRCA1 null scores are higher because of sample size (data not shown) | exact | 4 of 4 fields as printed |
| The paper's numbers against each other (scores from correlations, ratios from counts) | differs | 27 of 28 values of Tables 1 to 3 follow from the paper's own numbers: not Table 3, brca1 gap at 1e-3: 12488 / 3520.5 = 3.547, printed 3.6e0 |
| Additional file 3 (Golub), the 12 best gap/substitution pairs and their scores | agrees | 24 of 24 fields as printed |
| Additional file 3 (Golub), gap/substitution: pairs beyond the null quantiles | partly | 0 of 9 fields as printed, 3 more within noise |
| Additional file 3 (Golub), the 12 best on/off pairs and their scores | partly | 12 of 24 fields as printed |
| Additional file 3 (Golub), on/off: pairs beyond the null quantiles | differs | 0 of 9 fields as printed |
| Additional file 1 (Armstrong leukemia, ALL against AML): best pairs and permutation table | not attempted | not attempted |
| Additional file 2 (Bhattacharjee lung, carcinoid against normal): best pairs and permutation table | not attempted | not attempted |
| Additional file 4 (Gruvberger breast, ER negative against positive): best pairs and permutation table | not attempted | not attempted |
| Check: the package's logistic-regression scores against stats::glm | agrees | 4400 of 4400 logistic-regression scores equal stats::glm to 6 digits (a sample of pairs and the 100 most extreme of each data set and score) |
| Check: our colon matrix against the first author's own prepared file | agrees | our colon matrix equals the first author's own prepared file: largest difference 7.6e-07 over 62 x 2000 values, classes equal |
| Check: the package's matrix-product scores against stats::cor, all pairs | agrees | 4 of 4 runs (2 data sets, 2 scores): the matrix-product scores of all 5,519,531 pairs equal the scores from stats::cor within 1e-9 |
| The method as the R package corscor (R CMD check, tests, tutorial) | agrees | R package corscor: R CMD check OK; tests 60 passed, 0 failed, 0 skipped; tutorial rendering equals the committed TUTORIAL.md (figures by name) |

For a person to decide:

- fig2.brca1: claims hold (c1) but the cause of the gap is open; a person decides
- fig5.colon_gap: claims hold (c3) but the cause of the gap is open; a person decides
- table3.colon_gap: claims hold (c3) but the cause of the gap is open; a person decides
- fig5.colon_onoff: claims hold (c3) but the cause of the gap is open; a person decides
- table3.colon_onoff: claims hold (c3) but the cause of the gap is open; a person decides
- fig5.brca1_onoff: claims hold (c3) but the cause of the gap is open; a person decides
- table3.brca1_onoff: claims hold (c3) but the cause of the gap is open; a person decides
- fig6.brca1_gap: claims hold (c5) but the cause of the gap is open; a person decides
<!--/RESULTS-SUMMARY-->

<!-- from results_notes.json, numbers filled from the outputs (update_readmes.py); do not edit by hand -->
<!--RESULTS-PROSE-->
**As printed.** Tables 1 and 2 (all 42 values); all 504 samples of Figs 2 and 4 and 23 of their 24 dashed lines; the 50 genes, their order and the greys of both heat maps of Fig. 3; the four correlations of Fig. 6; the dashed lines of Fig. 5; BRCA1's gap/substitution column of Table 3 and the areas under Fig. 7's 20 curves, no further from the paper than our seeds are from each other; the 12 gap/substitution pairs of the Golub data. Settings behind these were found by search and are recorded as such in `results.json`: the rule that gives BRCA1's 2,654 genes, the heat map's clustering, the logit link of R 2.1.1 and the direction of the simulation's shift.

**Close, not as printed.** The permutation null. Three of Table 3's four columns and the bars of Fig. 5 differ from ours by more than our seeds do (colon gap/substitution at 1e-3: 28,767 pairs against 22,701; colon on/off at 1e-4: 202 against 167; BRCA1 on/off at 1e-3: 4668 against 5,063). The cause is open: a pooled null gives four of five colon on/off counts and nothing else (`figure-reproduction/experiments/`).

**Not as printed.** The on/off pairs of the Golub data: the published pairs have the printed scores, but 33 pairs score higher in our run. One dashed line of Fig. 2. The largest predictive score of BRCA1 gap/substitution (12.81 against an axis that ends at 12.71).

**Not attempted.** Additional data files 1 and 2 (gene filter not given), file 4 (data only in a Wayback Machine capture that answered HTTP 429), Fig. 1 (a drawing).

**The paper's conclusions on our run** (`claims` in `results.json`; holds: 8, holds in part: 1, does not hold: 0). In one line: the main claim, that the two correlation scores find gene pairs with joint differential expression far beyond chance in seconds, holds on our run; the conclusion about the four additional data sets holds in part, because only one of them could be run.
<!--/RESULTS-PROSE-->

## Kept local, not in the repository

`sources/` (the paper, its text, figures and additional data files, the downloaded data), `staging/`
(scratch runs) and `.rlib/` (a local R library) are git-ignored. The inputs are downloaded by
`figure-reproduction/pipeline/fetch_inputs.sh`.
