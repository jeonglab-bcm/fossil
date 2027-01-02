# PMC3421442 figure reproduction

Gottlieb A, Stein GY, Oron Y, Ruppin E, Sharan R. INDI: a computational framework for inferring drug
interactions and their associated recommendations. *Mol Syst Biol* 8:592 (2012).
[doi:10.1038/msb.2012.26](https://doi.org/10.1038/msb.2012.26). CC BY-NC-SA 3.0.

`published/figS1.png`, `figS6.png` and `figS7.png` are pictures of the paper's Supplementary Information
(CC BY-NC-SA 3.0, attribution above), exactly as embedded in its PDF (2400 x 1800 pixels). Nothing else of
the paper is in this folder. The supplement is downloaded by `pipeline/fetch_inputs.sh` from PMC's
open-access copy and checked by SHA-256; it is not committed.

## Results

<!-- full table from results.json (check_results.py --markdown); regenerate with pipeline/update_readmes.py -->

<!--RESULTS-TABLE-->
3 exact, 8 agrees, 18 partly, 5 differs, 17 not attempted; 21 open causes.

| Item | Verdict | Measure | Why |
| --- | --- | --- | --- |
| Fig. 1, assembly of the gold standard and layout of the validations | not attempted | not attempted | A diagram of the method; there is nothing to recompute. |
| Fig. 2, illustration of the INDI algorithm | not attempted | not attempted | A diagram of the method; there is nothing to recompute. |
| Fig. 3A and B, networks of severe CRDs and NCRDs between ATC classes | not attempted | not attempted | Needs the ATC class of each drug and the recommendation of each known and predicted interaction. The matrices carry blinded drug IDs and no recommendations; Table S2 names only the novel predictions. |
| Results: the gold standard in the supplement (5,039 CRDs over 352 drugs, 20,452 NCRDs over 671, 807 drugs, pairs scored) | exact | 7 of 7 fields as printed |  |
| Results: 74,104 DDIs of 1,227 drugs from DrugBank and Drugs.com, split into CRDs, PCRDs and NCRDs | not attempted | not attempted | The DrugBank 3 and Drugs.com (21 June 2011) extractions and the drug-CYP tables behind the split are not in the supplement; the supplement holds the result for 807 drugs under blinded IDs. The three counts add up to 74,104 (text.arithmetic). |
| Results: AUC 0.97±4e-4 on all 37,212 DDIs, PCRDs included | not attempted | not attempted | The 37,212 pairs include the PCRDs, which are not in the supplement (it holds the CRD and NCRD matrices only). |
| Table 1, All, CRDs | partly | 2 of 3 fields as printed | The CRD benchmark does not come back: AUC 0.7987 against 0.93, while the NCRD benchmark, run by the same code, does (0.9602 against 0.96). The likely cause is the archived data: the supplement's CRD matrix does not behave like a matrix in the drug order of the similarity matrices. With its drugs relabelled at random the AUC stays at 0.7715±0.0096 (the NCRD AUC falls from 0.9603 to 0.7543), and 388 pairs are in both the CRD and the NCRD matrix, as many as random relabelling gives (317±57), although the paper's two classes cannot share a pair. The supplement gives no way to recover the order, so the paper's CRD numbers cannot be tested with it, and the cause stays open. |
| Table 1, All, NCRDs | agrees | 2 of 3 fields as printed, 1 more within noise | Assumed: Negatives of the cross validation are drawn among the drugs with a known interaction of the same type (352 for CRDs, 671 for NCRDs). |
| Results: recall 0.89 and precision 0.84 at the best F1, CRDs | partly | 1 of 4 fields as printed, 1 more within noise | The CRD benchmark does not come back: AUC 0.7987 against 0.93, while the NCRD benchmark, run by the same code, does (0.9602 against 0.96). The likely cause is the archived data: the supplement's CRD matrix does not behave like a matrix in the drug order of the similarity matrices. With its drugs relabelled at random the AUC stays at 0.7715±0.0096 (the NCRD AUC falls from 0.9603 to 0.7543), and 388 pairs are in both the CRD and the NCRD matrix, as many as random relabelling gives (317±57), although the paper's two classes cannot share a pair. The supplement gives no way to recover the order, so the paper's CRD numbers cannot be tested with it, and the cause stays open. |
| Results: recall 0.93 and precision 0.88 at the best F1, NCRDs | agrees | 2 of 4 fields as printed, 2 more within noise | Assumed: Negatives of the cross validation are drawn among the drugs with a known interaction of the same type (352 for CRDs, 671 for NCRDs). |
| Table 1, chemically dissimilar drugs, CRDs | partly | 0 of 4 fields as printed, 1 more within noise | The CRD benchmark does not come back: AUC 0.7987 against 0.93, while the NCRD benchmark, run by the same code, does (0.9602 against 0.96). The likely cause is the archived data: the supplement's CRD matrix does not behave like a matrix in the drug order of the similarity matrices. With its drugs relabelled at random the AUC stays at 0.7715±0.0096 (the NCRD AUC falls from 0.9603 to 0.7543), and 388 pairs are in both the CRD and the NCRD matrix, as many as random relabelling gives (317±57), although the paper's two classes cannot share a pair. The supplement gives no way to recover the order, so the paper's CRD numbers cannot be tested with it, and the cause stays open. |
| Table 1, chemically dissimilar drugs, NCRDs | agrees | 1 of 4 fields as printed, 2 more within noise; claims hold: c4 | Drug count and AUC come back (299.4 drugs and AUC 0.9455 against 301 and 0.95). Only the standard deviation of the AUC over the 10 repeats differs (ours 0.002, paper 0.004); a standard deviation estimated from 10 repeats has a standard error of about a quarter of itself on each side, so the two differ by about 1.6 standard errors. |
| Table 1, drugs sharing no targets (NCRDs, 164±3 drugs, AUC 0.93±0.01) | not attempted | not attempted | Needs the targets of each drug. The supplement holds target-based similarities, averaged over each drug's targets, from which shared targets cannot be recovered. |
| Table 1, drugs with no ATC available (394 and 815 drugs) | not attempted | not attempted | The extended drug set (drugs lacking the ligand and ATC measures) is not in the supplement, which holds the 807 drugs with all seven measures. |
| Table S1, single similarity measures, CRDs | partly | 2 of 16 fields as printed, 6 more within noise | The CRD benchmark does not come back: AUC 0.7987 against 0.93, while the NCRD benchmark, run by the same code, does (0.9602 against 0.96). The likely cause is the archived data: the supplement's CRD matrix does not behave like a matrix in the drug order of the similarity matrices. With its drugs relabelled at random the AUC stays at 0.7715±0.0096 (the NCRD AUC falls from 0.9603 to 0.7543), and 388 pairs are in both the CRD and the NCRD matrix, as many as random relabelling gives (317±57), although the paper's two classes cannot share a pair. The supplement gives no way to recover the order, so the paper's CRD numbers cannot be tested with it, and the cause stays open. |
| Table S1, single similarity measures, NCRDs | partly | 11 of 16 fields as printed, 4 more within noise | The NCRD rows come back except three AUCs that sit just above the printed ones: 0.8774 for chemical similarity alone (paper 0.87), 0.9465 without ATC (paper 0.94) and 0.9567 without the target measures (paper 0.95±0.005). The gaps are 0.007 at most, but larger than the spread of our runs. |
| Results: no single measure reaches the combined AUC; ligand similarity is the best (0.86, 0.88); removing one measure costs less than 0.02 | partly | 3 of 6 fields as printed | The CRD benchmark does not come back: AUC 0.7987 against 0.93, while the NCRD benchmark, run by the same code, does (0.9602 against 0.96). The likely cause is the archived data: the supplement's CRD matrix does not behave like a matrix in the drug order of the similarity matrices. With its drugs relabelled at random the AUC stays at 0.7715±0.0096 (the NCRD AUC falls from 0.9603 to 0.7543), and 388 pairs are in both the CRD and the NCRD matrix, as many as random relabelling gives (317±57), although the paper's two classes cannot share a pair. The supplement gives no way to recover the order, so the paper's CRD numbers cannot be tested with it, and the cause stays open. |
| Table S4, ATC similarity excluded, CRDs | partly | 1 of 3 fields as printed, 1 more within noise | The CRD benchmark does not come back: AUC 0.7987 against 0.93, while the NCRD benchmark, run by the same code, does (0.9602 against 0.96). The likely cause is the archived data: the supplement's CRD matrix does not behave like a matrix in the drug order of the similarity matrices. With its drugs relabelled at random the AUC stays at 0.7715±0.0096 (the NCRD AUC falls from 0.9603 to 0.7543), and 388 pairs are in both the CRD and the NCRD matrix, as many as random relabelling gives (317±57), although the paper's two classes cannot share a pair. The supplement gives no way to recover the order, so the paper's CRD numbers cannot be tested with it, and the cause stays open. |
| Table S4, ATC similarity excluded and drug target similarities excluded, NCRDs | partly | 3 of 6 fields as printed | The NCRD rows come back except three AUCs that sit just above the printed ones: 0.8774 for chemical similarity alone (paper 0.87), 0.9465 without ATC (paper 0.94) and 0.9567 without the target measures (paper 0.95±0.005). The gaps are 0.007 at most, but larger than the spread of our runs. |
| Table S4, DrugBank and Drugs.com training sets; Results: overlap of each source's predictions with the other (10%, 25%, 32%, 18%) | not attempted | not attempted | The interaction matrices do not say which source each interaction came from. |
| Fig. S1, AUC against the Tanimoto cutoff, CRDs (with and without the ligand measure) | differs | 0 of 8 fields as printed | The CRD benchmark does not come back: AUC 0.7987 against 0.93, while the NCRD benchmark, run by the same code, does (0.9602 against 0.96). The likely cause is the archived data: the supplement's CRD matrix does not behave like a matrix in the drug order of the similarity matrices. With its drugs relabelled at random the AUC stays at 0.7715±0.0096 (the NCRD AUC falls from 0.9603 to 0.7543), and 388 pairs are in both the CRD and the NCRD matrix, as many as random relabelling gives (317±57), although the paper's two classes cannot share a pair. The supplement gives no way to recover the order, so the paper's CRD numbers cannot be tested with it, and the cause stays open. |
| Fig. S1, AUC against the Tanimoto cutoff, NCRDs (with and without the ligand measure) | partly | 4 of 7 fields as printed, 1 paper errors | The four 'NCRDs w/o ligand' points come back (largest gap of ours with the ligand measure from that line: 0.003). The green 'NCRDs' line does not: it reads 0.890 at Tc 0.5, where the paper's own Table 1 prints 0.95±0.004 for the same set and ours is 0.9455; its other three points read 0.915, 0.927, 0.936 against our 0.951, 0.956, 0.959. The figure and Table 1 disagree at Tc 0.5; the three other points have no printed counterpart to settle them. |
| Results: without the ligand measure the non-redundant AUC changes by less than 0.01 | agrees | 2 of 2 fields as printed | Assumed: Negatives of the cross validation are drawn among the drugs with a known interaction of the same type (352 for CRDs, 671 for NCRDs). |
| Fig. S6, INDI against the naive predictor of each measure, CRDs | partly | 1 of 8 fields as printed, 3 more within noise | The CRD benchmark does not come back: AUC 0.7987 against 0.93, while the NCRD benchmark, run by the same code, does (0.9602 against 0.96). The likely cause is the archived data: the supplement's CRD matrix does not behave like a matrix in the drug order of the similarity matrices. With its drugs relabelled at random the AUC stays at 0.7715±0.0096 (the NCRD AUC falls from 0.9603 to 0.7543), and 388 pairs are in both the CRD and the NCRD matrix, as many as random relabelling gives (317±57), although the paper's two classes cannot share a pair. The supplement gives no way to recover the order, so the paper's CRD numbers cannot be tested with it, and the cause stays open. |
| Fig. S6, INDI against the naive predictor of each measure, NCRDs | agrees | 8 of 8 fields as printed | Assumed: Negatives of the cross validation are drawn among the drugs with a known interaction of the same type (352 for CRDs, 671 for NCRDs).; Published values are read off the 2400 x 1800 picture with a pixel-to-data map fitted to the tick marks (residual at most 0.0005), and compared at ±0.005. |
| Fig. S7, ROC curves of INDI and of chemical similarity, CRDs | partly | 0 of 12 fields as printed, 1 more within noise | The CRD benchmark does not come back: AUC 0.7987 against 0.93, while the NCRD benchmark, run by the same code, does (0.9602 against 0.96). The likely cause is the archived data: the supplement's CRD matrix does not behave like a matrix in the drug order of the similarity matrices. With its drugs relabelled at random the AUC stays at 0.7715±0.0096 (the NCRD AUC falls from 0.9603 to 0.7543), and 388 pairs are in both the CRD and the NCRD matrix, as many as random relabelling gives (317±57), although the paper's two classes cannot share a pair. The supplement gives no way to recover the order, so the paper's CRD numbers cannot be tested with it, and the cause stays open. |
| Fig. S7, ROC curves of INDI and of GO similarity, NCRDs | agrees | 10 of 12 fields as printed, 2 more within noise | Assumed: Negatives of the cross validation are drawn among the drugs with a known interaction of the same type (352 for CRDs, 671 for NCRDs).; Published values are read off the 2400 x 1800 picture with a pixel-to-data map fitted to the tick marks (residual at most 0.0005), and compared at ±0.005. |
| Results: the naive predictor has AUC below 0.6 for every measure; chemical similarity is its best for CRDs, GO similarity for NCRDs | partly | 2 of 3 fields as printed, 1 paper errors | The CRD benchmark does not come back: AUC 0.7987 against 0.93, while the NCRD benchmark, run by the same code, does (0.9602 against 0.96). The likely cause is the archived data: the supplement's CRD matrix does not behave like a matrix in the drug order of the similarity matrices. With its drugs relabelled at random the AUC stays at 0.7715±0.0096 (the NCRD AUC falls from 0.9603 to 0.7543), and 388 pairs are in both the CRD and the NCRD matrix, as many as random relabelling gives (317±57), although the paper's two classes cannot share a pair. The supplement gives no way to recover the order, so the paper's CRD numbers cannot be tested with it, and the cause stays open. |
| Methods: a negative set twice the size changes the AUC by less than 1e-4 | differs | 0 of 2 fields as printed | Our AUC moves by 0.0020 (CRDs) and 0.0007 (NCRDs) with twice as many negatives. The difference of two 10-run means has a standard error of 0.00128 and 0.00025, so a change below 1e-4 cannot be resolved with 10 runs; the paper's own standard deviations (0.003 and 6e-4) give the same limit. |
| Results: 14,698 predicted CRDs (1,781 involving drugs with no known interaction) | partly | 0 of 3 fields as printed, 1 more within noise | The CRD benchmark does not come back: AUC 0.7987 against 0.93, while the NCRD benchmark, run by the same code, does (0.9602 against 0.96). The likely cause is the archived data: the supplement's CRD matrix does not behave like a matrix in the drug order of the similarity matrices. With its drugs relabelled at random the AUC stays at 0.7715±0.0096 (the NCRD AUC falls from 0.9603 to 0.7543), and 388 pairs are in both the CRD and the NCRD matrix, as many as random relabelling gives (317±57), although the paper's two classes cannot share a pair. The supplement gives no way to recover the order, so the paper's CRD numbers cannot be tested with it, and the cause stays open. |
| Results: 28,108 predicted NCRDs (3,208 involving drugs with no known interaction) | partly | 0 of 3 fields as printed, 1 more within noise | The NCRD prediction step is close in size (29,298 predicted against 28,108, 4% more; cutoff 0.470 against 0.477) but does not come back: 1.9% of our predictions are known CRDs (paper 5%), 2,065 involve drugs without a known interaction (paper 3,208), and the Pearson correlation is 0.42 (paper 0.48). Each of these counts uses the CRD matrix, which does not line up with the other matrices of the supplement (item data.crd_matrix): which pairs are known CRDs, and which drugs have no known interaction. The paper also had the PCRDs at hand. |
| Supplement, section 2: 8% of the predicted CRDs are known NCRDs, not significant | differs | 0 of 2 fields as printed | The CRD benchmark does not come back: AUC 0.7987 against 0.93, while the NCRD benchmark, run by the same code, does (0.9602 against 0.96). The likely cause is the archived data: the supplement's CRD matrix does not behave like a matrix in the drug order of the similarity matrices. With its drugs relabelled at random the AUC stays at 0.7715±0.0096 (the NCRD AUC falls from 0.9603 to 0.7543), and 388 pairs are in both the CRD and the NCRD matrix, as many as random relabelling gives (317±57), although the paper's two classes cannot share a pair. The supplement gives no way to recover the order, so the paper's CRD numbers cannot be tested with it, and the cause stays open. |
| Supplement, section 2: 5% of the predicted NCRDs are known CRDs (P = 5e-156) | partly | 1 of 2 fields as printed | The NCRD prediction step is close in size (29,298 predicted against 28,108, 4% more; cutoff 0.470 against 0.477) but does not come back: 1.9% of our predictions are known CRDs (paper 5%), 2,065 involve drugs without a known interaction (paper 3,208), and the Pearson correlation is 0.42 (paper 0.48). Each of these counts uses the CRD matrix, which does not line up with the other matrices of the supplement (item data.crd_matrix): which pairs are known CRDs, and which drugs have no known interaction. The paper also had the PCRDs at hand. |
| Supplement, section 1: known against predicted CRD interactors per drug (Spearman 0.77, Pearson 0.79) | differs | 0 of 2 fields as printed | The CRD benchmark does not come back: AUC 0.7987 against 0.93, while the NCRD benchmark, run by the same code, does (0.9602 against 0.96). The likely cause is the archived data: the supplement's CRD matrix does not behave like a matrix in the drug order of the similarity matrices. With its drugs relabelled at random the AUC stays at 0.7715±0.0096 (the NCRD AUC falls from 0.9603 to 0.7543), and 388 pairs are in both the CRD and the NCRD matrix, as many as random relabelling gives (317±57), although the paper's two classes cannot share a pair. The supplement gives no way to recover the order, so the paper's CRD numbers cannot be tested with it, and the cause stays open. |
| Supplement, section 1: known against predicted NCRD interactors per drug (Spearman 0.59, Pearson 0.48) | partly | 1 of 2 fields as printed | The NCRD prediction step is close in size (29,298 predicted against 28,108, 4% more; cutoff 0.470 against 0.477) but does not come back: 1.9% of our predictions are known CRDs (paper 5%), 2,065 involve drugs without a known interaction (paper 3,208), and the Pearson correlation is 0.42 (paper 0.48). Each of these counts uses the CRD matrix, which does not line up with the other matrices of the supplement (item data.crd_matrix): which pairs are known CRDs, and which drugs have no known interaction. The paper also had the PCRDs at hand. |
| Table S2, the novel predicted CRDs and NCRDs (11,445 and 18,601) | exact | 2 of 2 fields as printed |  |
| Table S3, novel predictions in drug combinations (3 CRDs, 12 NCRDs, two 'generally avoid') | exact | 3 of 3 fields as printed |  |
| Table 2, AUC of each predicted recommendation; Table S5, validation P-values | not attempted | not attempted | Needs the recommendation of each known interaction (Drugs.com and DrugBank descriptions); the interaction matrices are 0/1. |
| Table 2, % of predictions per recommendation, recounted from Table S2 | partly | 8 of 14 fields as printed | 8 of 14 percentages come back from Table S2. Table S2 lists the novel predictions only (11,445 of 14,698 CRDs and 18,601 of 28,108 NCRDs); Table 2 is over all predictions, and the predictions that are known PCRDs are not in the supplement. |
| Table S6, AUC and validation P-value of each predicted CYP | not attempted | not attempted | Needs the CYPs named in the description of each known CRD; the CRD matrix is 0/1. |
| Table S6, % of predictions per CYP, recounted from Table S2 | partly | 1 of 7 fields as printed | One of seven percentages comes back from Table S2 (CYP2B6); the largest gap is CYP3A4, 80.6% against 61%. Table S2 lists the 11,445 novel predicted CRDs; Table S6 is over all 14,698, and the 3,253 predictions that are known PCRDs or NCRDs are not in the supplement. They cannot explain CYP3A4, so Table S6's percentages are not shares of the predictions in Table S2. |
| Figs S2 to S4 and supplement section 1: interactors against indications, side effects and approval year | not attempted | not attempted | Needs each drug's indications, side effects and approval year; the drug IDs are blinded and none of these are in the supplement. |
| Fig. S5, P-values of the overlap with Drugs.com interactions against the cutoff | not attempted | not attempted | Needs the source of each interaction (DrugBank or Drugs.com), which the matrices do not give. |
| Results: overlap of the predictions with PCRDs (12%, 28%), with interactions mined from AERS (39%, 33%), tissue and co-morbidity validations | not attempted | not attempted | Needs the PCRD list, the drug names behind the blinded IDs (to join Tatonetti et al.'s list), drug-disease and drug-tissue associations. None is in the supplement. |
| Results: known and predicted DDIs among 1,988 drug pairs over-reported in the FDA Adverse Event Reporting System | not attempted | not attempted | Needs the drug names behind the blinded IDs to join the AERS reports, and the PCRD list. The percentages add up as the abstract says (text.arithmetic). |
| Results: severe DDIs in the chronic medications of 9,413 patients of the Rabin Medical Center, and their admissions | not attempted | not attempted | Private patient records; never public, and this reproduction does not ask for them. |
| Results: known and predicted DDIs among the Drug Combination Database's combinations (12%, 19%, 6%, 13%) | not attempted | not attempted | Needs the drug names behind the blinded IDs to join DCDB. The novel predictions in combinations are recounted from Table S3 (item tableS3). |
| Statements recomputed from the paper's own numbers and supplement | agrees | 18 of 18 statements recomputed from the paper's own numbers and supplement came back (output/supplement.json lists each) |  |
| Supplementary File S1: the CRD and NCRD matrices are in the drug order of the similarity matrices (a test of the archived data, not a result of the paper) | differs | 388 pairs are in both the CRD and the NCRD matrix (0 if both are in one drug order; 317±57 with the CRD drugs relabelled at random). Cross-validation AUC as given and relabelled: CRDs 0.7981 and 0.7715, NCRDs 0.9603 and 0.7543 | The CRD matrix of Supplementary File S1 does not line up with the similarity matrices; the NCRD matrix does. 388 pairs are in both matrices (random relabelling: 317±57), although the paper's classes are disjoint. With its drugs relabelled at random, the CRD matrix gives a cross-validation AUC of 0.7715±0.0096 against 0.7981 as given; the NCRD matrix gives 0.7543±0.0072 against 0.9603. This is a statement about the archived file, not about the paper's results. |
| The authors' code | not attempted | not attempted | The authors' MATLAB code was never released; the paper's link is a form that looks up precomputed predictions. The method is rebuilt from the text as the package indi_ddi and checked against the paper only. |
| Python package indi_ddi and its tutorial | agrees | indi-ddi 0.1.0: wheel installed in a fresh environment and imported from it; tests 7 passed; tutorial 6 cells compared, 0 skipped (nondeterministic); TUTORIAL.md in sync |  |
<!--/RESULTS-TABLE-->

<!--CLAIMS-LINE-->The NCRD claim holds: our cross-validation AUC is 0.9602 (paper 0.96). The CRD claim does not hold in our run, 0.7987 (paper 0.93), but the run cannot test it: the CRD matrix of the supplement does not behave like a matrix in the drug order of its similarity matrices. Of the other three claims, on single measures, on chemically dissimilar drugs and on the naive predictor, 2 hold in our run; for CRDs they rest on the same matrix.<!--/CLAIMS-LINE-->

## What the code does, against the paper

| Step | Paper (Materials and methods) | Here |
| --- | --- | --- |
| Data | 807 drugs with all seven similarity measures; 5,039 CRDs and 20,452 NCRDs among them | Supplementary File S1 as archived: the same counts. The CRD matrix does not line up with the similarity matrices (`alignment.py`) |
| Features | For each two measures, the maximum over known interactions of the geometric mean of the two similarities; 49 features | `indi_ddi.pair_features`; each known interaction in both orders, the pair itself left out |
| Classifier | Logistic regression, MATLAB `glmfit` | `indi_ddi.fit_logistic`: the same iteratively reweighted least squares, up to 100 iterations, tolerance 1e-6 |
| Negatives | "A randomly generated negative set, of the same size as the positive set"; twice the size changes the AUC by less than 1e-4 | Pairs with no known interaction of the type, among the drugs that have one (352 and 671). Found by search: see the README one level up |
| Cross validation | 10-fold, repeated 10 times; AUC, and precision and recall at the best F1 | The same; one AUC per run over the pooled folds; mean and standard deviation over the 10 runs |
| Non-redundant sets | Take the most similar pair, remove one of its drugs at random, until no pair reaches the Tanimoto cutoff; 10 repeats | `indi_ddi.nonredundant_drugs`, from the drugs with an interaction of the type |
| Naive predictor | The similarity of the two drugs of a pair | The same, against every pair without a known interaction among the type's drugs |
| Prediction | Train on all known interactions and a negative set, score the rest; a second negative set scores the first; cut at the best-F1 score | `indi_ddi.score_all_pairs`, 5 seeds, cut at the mean best-F1 cutoff of the cross validation |
| Recommendations and CYPs | One classifier per recommendation and per CYP | Not attempted: the labels are not in the supplement |

## Layout

```text
figure-reproduction/
├── main.nf, nextflow.config, requirements.txt
├── results_notes.json          labels, assumptions and causes of results.json (written by hand)
├── results.json                the repository's results check: our value for every compared field
├── pipeline/
│   ├── fetch_inputs.sh         downloads and SHA-256 checks
│   ├── common.py               file names, the order of the measures, the seed
│   ├── features.py             the 49 features of every drug pair, for both types
│   ├── crossval.py             Tables 1, S1 and S4, Figs S6 and S7, the best-F1 cutoff, other negative sets
│   ├── nonredundant.py         Table 1's second row and Fig. S1
│   ├── predict.py              the predictions and the counts made on them
│   ├── variants.py             the hypotheses about the method: negatives, symmetric features, a longer fit, a hidden test fold
│   ├── alignment.py            the test of the supplement's matrices: as given against randomly relabelled drugs,
│   │                           and a score from the drugs' numbers of known interactions alone
│   ├── supplement.py           recounts of the gold standard and of Tables S2 and S3, and the paper's arithmetic
│   ├── figures.py              the published values read off the pictures, ours drawn on the published frames
│   ├── build_results.py        results.json from the notes and the run
│   ├── make_results_check.py   figure-reproduction/results.json
│   ├── build_page.py           the results page
│   ├── update_readmes.py       the tables of the two READMEs
│   ├── check_reproduction.py   fresh run against the committed outputs
│   └── check_results.py, compare_runs.py, check_package.py   from Paper2Repro
├── published/                  Figs S1, S6 and S7 as embedded in the supplement's PDF
└── output/                     every number and render of the run
```

## Run

From the repository root (Python 3.12, Java 21, Nextflow 26.04.3):

```bash
pip install -r PMC3421442/figure-reproduction/requirements.txt ./PMC3421442/package
```

```bash
nextflow run PMC3421442/figure-reproduction/main.nf --outdir results
```

The run takes about 7 minutes on 4 cores and at most 3 GB of memory per task. `--extract` also downloads
the Supplementary Information PDF and checks that its embedded pictures equal the ones under `published/`
(needs `poppler-utils`). `--sources DIR` uses local copies of the downloads.
`.github/workflows/reproduce-pmc3421442.yml` runs it on every pull request that touches this paper.

CI runs it in the repository's image, `ghcr.io/jeonglab-bcm/fossil-ci@`
`sha256:6a087f7cba05f4cb7b5e2a9f4ffe978ebb11e6dc9e9618ca0ce828eb4f1460fb`.

## Pipeline steps

1. `FETCH`: the supplement's three files, SHA-256 checked; the nine matrices from the archive.
2. `PUBLISHED`: with `--extract`, the pictures of the PDF against `published/`.
3. `FEATURES`: the 49 features of all 325,221 drug pairs, for CRDs and NCRDs.
4. `CROSSVAL`, `NONREDUNDANT`, `PREDICT`: every compared number of the benchmark and of the predictions.
5. `VARIANTS`, `ALIGNMENT`: the tests behind the causes.
6. `SUPPLEMENT`: the recounts of the paper's own tables.
7. `FIGURES`: the published values, the renders and the overlays.
8. `PACKAGE`: `check_package.py` on `indi-ddi`.
9. `RESULTS`: `results.json`, the results page, `figure-reproduction/results.json`, and the check against the committed outputs.
10. `CHECK`: fails the run when any check fails.

## Figures

Figs S1, S6 and S7 exist only as pictures. `figures.py` fits a pixel-to-data map to the tick marks of each
frame, reads the published points by colour, removes them, and draws our values in their place on the same
frame (`output/figSN_ours.png`). `figSN_overlay.png` puts the published picture in the red channel and ours
in green and blue. The curves drawn for Fig. S7 are those of the first of our 10 runs; the compared points
are the means of the 10 runs. The compared numbers are the values read off the pictures, at ±0.005, not pixel scores:
the frames are the same picture by construction.

## Limits

- The authors' code is not public, so the method is rebuilt from the text and checked against the paper only.
- The CRD results cannot be tested with the supplement as archived (see the README one level up). Our CRD
  numbers are reported as they come out, and their verdicts are left as computed.
- The random negative sets are ours: the paper's seeds and MATLAB's generator are not available. Each
  compared mean carries the spread of our 10 runs.
- The committed outputs are those of the x86-64 CI run. The same run on aarch64 (an arm64 build of the CI
  image) gives the same verdicts and differs in one compared number: one run of the NCRD AUC with the
  side-effect measure alone, 0.567392 against 0.567391. A few values of `figures.json` differ below 1e-9.
- The published values of the three figures are read from pixels; one pixel is 0.0002 to 0.0007 in data units.
- The supplement has one scripted source, PMC's open-access copy on AWS. Europe PMC's web service answered
  500 and its archive 403 on 2026-12-30, so `fetch_inputs.sh` has no fallback mirror; `--sources DIR` takes
  local copies.
- Recommendations, CYPs, the source split, the external validations and the patient records are not in the
  supplement and are not attempted.
