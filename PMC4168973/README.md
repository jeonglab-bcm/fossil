# PMC4168973: A novel model to combine clinical and pathway-based transcriptomic information for the prognosis prediction of breast cancer (Huang et al. 2014)

Huang S, Yee C, Ching T, Yu H, Garmire LX. A novel model to combine clinical and pathway-based
transcriptomic information for the prognosis prediction of breast cancer. *PLoS Comput Biol*
10(9):e1003851 (2014). [doi:10.1371/journal.pcbi.1003851](https://doi.org/10.1371/journal.pcbi.1003851),
[PMC4168973](https://pmc.ncbi.nlm.nih.gov/articles/PMC4168973/), issue
[jeonglab-bcm/fossil#70](https://github.com/jeonglab-bcm/fossil/issues/70).

The paper is © 2014 Huang et al., published under the
[Creative Commons Attribution 4.0 License](https://creativecommons.org/licenses/by/4.0/). This folder
does not contain the paper, its full text or its supplements; `figure-reproduction/published/` holds
Figs 1, 3 to 6 and S1 to S4 (the PLOS original files, converted to PNG, unchanged) for comparison,
under that licence and with this attribution.

The paper scores 403 KEGG and BioCarta pathways in each tumour with pathifier's pathway deregulation
score (PDS), selects pathways with an L1-penalized Cox model on one breast cancer data set (Miller,
236 patients) and tests the prognostic index on three others (Pawitan, Ivshina, Desmedt); it then
compares the pathway model with gene-based, clinical, combined and NKI70 models (Figs 4 to 6, S1 to
S4, Tables 2 and 3). The analysis was done in R and the code was not released. We rebuilt it from the
paper's text as the R package [`package/`](package/) (`pdscox`) and reran every step on the public
data.

| Folder | Content |
| --- | --- |
| [`figure-reproduction/`](figure-reproduction/) | The Nextflow pipeline: inputs, PDS, Table 1, Figs 1 and 3 to 6, Tables 2 and 3, Figs S1 to S4, the text's claims, pixel scores of every Kaplan-Meier and ROC panel, and the check against the committed outputs. |
| [`package/`](package/) | `pdscox`, the method as an installable R package, with example data, tests and a [tutorial](package/tutorial/TUTORIAL.md). |
| [`results.json`](results.json) | Every figure, table and claim of the paper, with our values and computed verdicts. |
| [`session/`](session/) | The ledger of the session that made this reproduction. |

Results page: <https://jeonglab-bcm.github.io/fossil/PMC4168973/>

Install the package: `remotes::install_github("jeonglab-bcm/fossil/PMC4168973/package")`.

## Results

<!-- summary and table from results.json (check_results.py --markdown); do not edit by hand -->
<!--RESULTS-SUMMARY-->
1 exact, 13 agrees, 22 partly, 7 inconclusive, 15 differs, 4 not attempted; 42 open causes.

| Item | Verdict | Measure |
| --- | --- | --- |
| Table 1, training set (Miller) | partly | 39 of 40 fields as printed, 5 paper errors |
| Table 1, test set 1 (Pawitan) | agrees | 14 of 14 fields as printed |
| Table 1, test set 2 (Ivshina) | partly | 37 of 40 fields as printed |
| Table 1, test set 3 (Desmedt) | partly | 29 of 30 fields as printed |
| Fig. 1A, PAM50 heatmap | not attempted | not attempted |
| Fig. 1A, chi-square p of ER, PG, p53, grade and LN against relapse (Miller) | agrees | 5 of 5 fields as printed |
| Fig. 1A and text, chi-square p of the two PAM50 clusters against relapse | differs | 0 of 1 fields as printed |
| Fig. 1B to E and text, log-rank p of LN, grade, p53, size, ER and PG (Miller) | agrees | 6 of 6 fields as printed |
| Fig. 1B, Kaplan-Meier by lymph node status | agrees | 97.90% within 2 px (pass 90.0%, best control 81.0%) |
| Fig. 1C, Kaplan-Meier by grade | agrees | 96.16% within 2 px (pass 90.0%, best control 79.1%) |
| Fig. 1D, Kaplan-Meier by p53 status | agrees | 98.37% within 2 px (pass 90.0%, best control 80.0%) |
| Fig. 1E, Kaplan-Meier by tumour size | agrees | 96.72% within 2 px (pass 90.0%, best control 77.4%) |
| Fig. 2, workflow of the model | not attempted | not attempted |
| Fig. 3, heatmap of the 15 selected pathways | not attempted | not attempted |
| Fig. 3, chi-square p of ER, PG, p53, grade and LN against relapse (more digits) | agrees | 5 of 5 fields as printed |
| Fig. 3 and text, PDS clusters against relapse and median-PDS correlation | differs | 0 of 3 fields as printed |
| Table 2, pathway-based genomic model: pathways and coefficients | partly | 3 of 30 fields as printed |
| Table 2, univariate Cox p of the 15 pathways on our scores | differs | 0 of 15 fields as printed |
| Table 2, clinical model: features and coefficients | agrees | 9 of 9 fields as printed |
| Table 2, univariate Cox p of LN, size, grade and p53 | agrees | 4 of 4 fields as printed |
| Table 2 and text, combined model: pathways kept and clinical features | partly | 4 of 5 fields as printed |
| Fig. 4 and text, log-rank p and AUC of the genomic model on the four sets | partly | 1 of 8 fields as printed |
| Fig. 4A, training set (Miller) | partly | 42.20% within 2 px (pass 90.0%, best control 38.6%) |
| Fig. 4B, test set 1 (Pawitan) | partly | 33.08% within 2 px (pass 90.0%, best control 31.9%) |
| Fig. 4C, test set 2 (Ivshina) | inconclusive | 24.22% within 2 px (pass 90.0%, best control 27.4%) |
| Fig. 4D, test set 3 (Desmedt) | inconclusive | 7.07% within 2 px (pass 90.0%, best control 13.6%) |
| Fig. 4E, ROC curves of the genomic model | inconclusive | 11.26% within 2 px (pass 90.0%, best control 11.4%) |
| Fig. S1 and text, AUC falls as fewer pathways are kept | differs | median AUC 1/2 0.718, 1/4 0.720, 1/8 0.709, 1/16 0.708; 1/2 against 1/4 t-test p 0.184; AUC range 0.664 to 0.850 (paper: decreasing, p < 0.05, 0.69 to 0.81) |
| Fig. S1, medians of the AUC boxplots with 1/2 to 1/16 of the pathways | differs | 0 of 4 fields as printed |
| Fig. 5 and text, log-rank p and AUC of the gene- and pathway-based models | partly | 0 of 16 fields as printed, 1 more within noise |
| Fig. 5A, Miller gene-based model | inconclusive | 58.24% within 2 px (pass 90.0%, best control 76.8%) |
| Fig. 5B, Miller pathway-based model | partly | 66.37% within 2 px (pass 90.0%, best control 56.9%) |
| Fig. 5C, Pawitan gene-based model | partly | 56.01% within 2 px (pass 90.0%, best control 49.7%) |
| Fig. 5D, Pawitan pathway-based model | partly | 56.43% within 2 px (pass 90.0%, best control 52.5%) |
| Fig. 5E, Ivshina gene-based model | inconclusive | 15.51% within 2 px (pass 90.0%, best control 35.0%) |
| Fig. 5F, Ivshina pathway-based model | partly | 62.48% within 2 px (pass 90.0%, best control 56.7%) |
| Fig. 5G, Desmedt gene-based model | differs | 0.69% within 2 px (pass 90.0%, best control 6.9%) |
| Fig. 5H, Desmedt pathway-based model | differs | 0.85% within 2 px (pass 90.0%, best control 27.9%) |
| Fig. 5I, ROC curves of the gene- and pathway-based models | partly | 7.89% within 2 px (pass 90.0%, best control 7.6%) |
| Text: pathway-based models beat gene-based models on all four sets | differs | pathway-based better than gene-based (lower p and higher AUC) in 1 of 4 sets: pawitan |
| Fig. S2: LOOCV, pathway-based above gene-based on all four sets (t-test p < 0.001) | differs | LOOCV: pathway-based above gene-based with t-test p < 0.001 for both p and AUC in 2 of 4 sets |
| Fig. S2, medians of the leave-one-out boxplots, gene- against pathway-based | differs | 0 of 16 fields as printed |
| Fig. S3 and text, NKI70 on the training set: log-rank p and AUC | differs | 0 of 2 fields as printed |
| Fig. S3, ROC of NKI70 and the pathway-based model | inconclusive | 15.38% within 2 px (pass 90.0%, best control 18.5%) |
| Fig. 6 and text, log-rank p and AUC of the genomic, combined and clinical models | partly | 3 of 12 fields as printed |
| Fig. 6A, Miller genomic model | partly | 43.12% within 2 px (pass 90.0%, best control 38.4%) |
| Fig. 6B, Ivshina genomic model | inconclusive | 22.65% within 2 px (pass 90.0%, best control 27.1%) |
| Fig. 6C, Miller combined model | partly | 34.71% within 2 px (pass 90.0%, best control 31.8%) |
| Fig. 6D, Ivshina combined model | partly | 45.65% within 2 px (pass 90.0%, best control 42.4%) |
| Fig. 6E, Miller clinical model | agrees | 99.68% within 2 px (pass 90.0%, best control 80.2%) |
| Fig. 6F, Ivshina clinical model | partly | 28.74% within 2 px (pass 90.0%, best control 28.7%) |
| Fig. 6G, ROC curves of the three models | partly | 17.23% within 2 px (pass 90.0%, best control 15.1%) |
| Text: combined beats genomic beats clinical, on Miller and Ivshina | differs | combined, then genomic, then clinical, by AUC and by log-rank p (as the paper's Fig. 6 has it): miller by AUC yes, by p no; ivshina by AUC yes, by p yes |
| Fig. S4: LOOCV, combined above pathway above clinical (t-test p < 0.001) | differs | LOOCV: combined above pathway above clinical, for the AUC and for -log10 p, each with t-test p < 0.001 (the two panels of Fig. S4): miller by AUC yes, by p no; ivshina by AUC yes, by p yes |
| Fig. S4, medians of the leave-one-out boxplots, genomic, clinical and combined | differs | 0 of 12 fields as printed |
| Table 3, genomic-model counts and weighted counts of the top 30 genes | agrees | 60 of 60 fields as printed |
| Table 3, combined-model counts and weighted counts of the top 30 genes | not attempted | not attempted |
| Text: 265 genes shared by the pathways of the genomic and the combined model, 'about 60%' of the genomic model's genes | partly | 1 of 2 fields as printed |
| Discussion: genes covered by the 403 pathways and expressed ('over N' statements) | partly | 5 of 6 fields as printed |
| Statements of the text against the paper's own tables and figure titles | exact | 10 of 10 fields as printed, 7 paper errors |
| Text: the main claims on our run (test p < 0.0005, average test AUC 0.68, combined 3 orders better) | differs | 0 of 3 fields as printed |
| R package pdscox and its tutorial | agrees | R package pdscox: R CMD check OK; tests 23 passed, 0 failed, 0 skipped; tutorial rendering equals the committed TUTORIAL.md (figures by name) |

For a person to decide:

- figS3.nki70: claims hold (beats_nki70) but the cause of the gap is open; a person decides
- figS3: claims hold (beats_nki70) but the cause of the gap is open; a person decides
<!--/RESULTS-SUMMARY-->

<!-- from results_notes.json, numbers filled from the outputs (update_readmes.py); do not edit by hand -->
<!--RESULTS-PROSE-->
**As printed.** Table 1's counts, apart from two slips of the paper, one last digit and the size classes (below); Fig. 1's five chi-square and six log-rank p-values and its four Kaplan-Meier panels (96 to 98% of the curve pixels within 2 px); the clinical model of Table 2, whose four coefficients come back to all six decimals, with its univariate p-values, its Fig. 6E curves (99.7%) and its two AUCs; Table 3's genomic columns; four of the five 'over N' statements of the Discussion's gene counts, as inequalities. Settings behind these were found by search and are recorded as such in `results.json`: the size groups of Fig. 1E (21 and 35 mm; the legend prints 21 and 42), the clinical model's patients (the 222 without a missing value) and its penalty (the cross-validated median rounded to exactly 8), the plain log-rank test (rho = 0) behind the 'Wilcoxon log-rank' p-values, time 0 for the two Miller patients without a relapse time, Pawitan's relapse-free time, and the log2 reading of the expression cutoff, without which two of the four inequalities fail.

**Not as printed, on data that do not depend on the pathway scores.** NKI70 (p 0.0076 against 2.58e-3, AUC 0.64 against 0.62); the clinical model's two log-rank p-values (8.6e-11 against 2.21e-10, 1.6e-5 against 2.7e-3); the PAM50 cluster p of Fig. 1A and the PAM50 correlation of the text (0.17 against 0.08); in Table 1, Miller's mean relapse-free survival (8.168 against 8.167), Ivshina's tumours under 10 mm (15 against 14) and the 50 mm tumours, which the paper counts by two rules.

**The pathway model does not come back.** On our pathway scores 11 of the paper's 15 pathways are more than ten times weaker than printed, our model keeps 9 pathways (3 of them the paper's) and it does not carry to Desmedt (p 0.49 against 3.73e-4). The cause is open. The nearest lead is a leak of the outcome into the scores (pathifier given the non-relapse patients as its reference group): it moves the 15 pathways, the number of selected pathways and some AUCs towards the paper, but not the 15 pathways themselves, the training p-value or anything on Desmedt (`figure-reproduction/experiments/pds_nonrelapse_reference.txt`, `pds_pooled_reference.txt`).

**The paper's conclusions on our run** (`claims` in `results.json`; holds: 1, holds in part: 4, does not hold: 1). Predictive on the test sets: in part. At the paper's threshold (log-rank p < 0.0005) the genomic model separates the risk groups of 1 of the 3 test sets (Ivshina, p 2.8e-8, which shares 232 of its 249 arrays with the training set); at p < 0.05 of 2 (Pawitan as well, p 0.0044; not Desmedt, p 0.49). Fewer pathways, lower AUC (Fig. S1): no; the median AUC stays at 0.718, 0.720, 0.709 and 0.708 (1/2 against 1/4: t-test p 0.18). Pathway beats gene: in part, on 1 of 4 sets (Pawitan). Combined beats single: in part. The combined model has the highest AUC and the lowest p on both sets (Miller 0.80 against 0.75 genomic and 0.74 clinical; Ivshina 0.70, 0.67, 0.65), and its p is three orders of magnitude below both single models on Miller but only 1.8 orders below the genomic model on Ivshina. Selected pathways beat PAM50: in part. The two clusters of the pathway scores are more strongly associated with relapse than the two PAM50 clusters (chi-square p 1.9e-4 for the pathways our model selects and 0.23 for the paper's 15, against 1), but the median score correlates less with relapse than the median PAM50 expression (0.157 and 0.047 against 0.170). Better than NKI70 on the training set: yes (p 1.7e-8 against 0.0076, AUC 0.75 against 0.64), although NKI70's two numbers are not as printed and that gap is open, so a person decides on those two items. In one line: the main claim, a pathway model that predicts relapse on three test sets, holds in part on our run (one test set at the paper's threshold, and that one is mostly training data); every conclusion that does not hold in full traces to our pathway scores not being the paper's, a cause that is still open.
<!--/RESULTS-PROSE-->

## Kept local, not in the repository

`sources/` (the paper, its text, figure and supplement files, the downloaded data) and `work/`
(scratch runs) are git-ignored. The data are downloaded by
`figure-reproduction/pipeline/fetch_inputs.sh`.
