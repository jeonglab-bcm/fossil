# Experiments

One-off tests behind the causes in `../../results.json`. They are not part of the pipeline run and CI
does not rerun them. Each was run once on 2026-12-30 in the CI image (aarch64 build), with the package
`corscor` of this folder installed and the prepared data of the pipeline's `PREPARE` step.

| File | Question | Run as |
| --- | --- | --- |
| `table3_hypotheses.R`, `.json` | Table 3, colon: do other data preparations, the other correlation, labels drawn freely, a pooled null or 10 or 1,000 permutations give the printed counts? | `Rscript table3_hypotheses.R DOWNLOADS OUT.json` |
| `null_variants.R`, `.txt` | Table 3, both data sets: labels drawn freely and a pooled null against our scheme. The columns `bars L1` and `first` are not filled (NA) and are not used. | `Rscript null_variants.R DATA_DIR published_values.json` |
| `golub_null_variants.R`, `.txt` | The same for the two tables of Additional data file 3. | `Rscript golub_null_variants.R golub.rds` |
| `golub_onoff.R`, `.txt` | Additional data file 3, on/off pairs: floor values ranked apart, and genes with floor values left out. | `Rscript golub_onoff.R golub.rds` |
| `golub_onoff_correlation.R`, `.txt` | Additional data file 3, on/off pairs: Spearman, Pearson and Kendall correlations. | `Rscript golub_onoff_correlation.R golub.rds` |
| `glm_link.R`, `.txt` | Fig. 6, BRCA1: the largest predictive scores and the fits that do not converge. Run with the link cut at 30 (the variant, not the main run: on/off 0.2837 with 645 such fits; the main run has 0.2865 with 633). The largest gap/substitution score and its four fits are the same under both links. | `Rscript glm_link.R brca1.rds` |
| `filter_search.py`, `filter_search_mll.txt`, `filter_search_lung.txt` | Additional data files 1 and 2: which threshold and filter gives 6,177 and 3,171 genes? None of those tried. | `python3 -I filter_search.py FILE.dbc CLASS1,CLASS2` |

The data for `filter_search.py` are the Elvira DBC copies of the Armstrong leukemia data (72 samples,
12,582 probe sets) and of the Bhattacharjee lung data (203 samples, 12,600 probe sets), from
`https://leo.ugr.es/elvira/DBCRepository/` (`Leukemia/MLL_Leukemia.zip`, `LungCancer/LungCancer-Harvard1.zip`).
They are not downloaded by the pipeline.

Tests made in the session whose scripts were not kept are described in the hypotheses of `results.json`
with their numbers: the search over 432 clustering variants for the heat map's order (its result, and
five other orders, are recomputed on every run as `fig3_*_order_*` in `output/comparison.json`), and the
simulation's shift (recomputed on every run as `gap_shift_one` and `gap_shift_along` in `output/sim.json`).
