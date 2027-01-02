# PMC3421442: INDI, inferring drug interactions (Gottlieb et al. 2012)

Gottlieb A, Stein GY, Oron Y, Ruppin E, Sharan R. INDI: a computational framework for inferring drug
interactions and their associated recommendations. *Molecular Systems Biology* 8:592 (2012).
[doi:10.1038/msb.2012.26](https://doi.org/10.1038/msb.2012.26),
[PMC3421442](https://pmc.ncbi.nlm.nih.gov/articles/PMC3421442/).

The paper is an open-access article under
[CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/). This folder does not contain the
paper, its full text or its supplement. `figure-reproduction/published/` holds three pictures of its
Supplementary Information (Figs S1, S6 and S7), as embedded in the supplement's PDF, for comparison only,
redistributed for non-commercial use under the same licence with the attribution above. The renders under
`figure-reproduction/output/` are drawn on copies of those pictures and carry the same licence.

INDI predicts drug-drug interactions of two kinds: CYP-related (CRDs) and non-CYP-related (NCRDs). It scores
a drug pair by its similarity to pairs that are known to interact, over seven drug-drug similarity measures,
and combines the 49 scores with a logistic regression. The paper reports cross-validation AUCs of 0.93 for
CRDs and 0.96 for NCRDs. Its code was never released. Its Supplementary File S1 gives the seven similarity
matrices and the two matrices of known interactions for 807 drugs under blinded IDs, "to allow readers to
repeat the cross validation analysis". We rebuilt the method from the paper's text as the Python package
[`package/`](package/) (`indi-ddi`) and ran it on that file.

This is research software. Nothing here is clinical advice, and no patient record is used.

| Folder | Content |
| --- | --- |
| [`figure-reproduction/`](figure-reproduction/) | The Nextflow pipeline: the downloads, the cross validations, the predictions, the test of the supplement's matrices, the figures drawn on the published frames, the checks. |
| [`package/`](package/) | `indi-ddi`, the method as an installable Python package, with example data, tests and an [executed tutorial](package/tutorial/TUTORIAL.md). |
| [`results.json`](results.json) | Every figure, table and claim of the paper, with our values and computed verdicts. |
| [`session/`](session/) | The ledger of the session that made this reproduction. |

Results page: <https://jeonglab-bcm.github.io/fossil/PMC3421442/>

## Results

<!-- summary from results.json (check_results.py); the full table, with the causes: figure-reproduction/README.md -->

<!--RESULTS-SUMMARY-->
3 exact, 8 agrees, 18 partly, 5 differs, 17 not attempted; 21 open causes.

| Item | Verdict | Measure |
| --- | --- | --- |
| Fig. 1, assembly of the gold standard and layout of the validations | not attempted | not attempted |
| Fig. 2, illustration of the INDI algorithm | not attempted | not attempted |
| Fig. 3A and B, networks of severe CRDs and NCRDs between ATC classes | not attempted | not attempted |
| Results: the gold standard in the supplement (5,039 CRDs over 352 drugs, 20,452 NCRDs over 671, 807 drugs, pairs scored) | exact | 7 of 7 fields as printed |
| Results: 74,104 DDIs of 1,227 drugs from DrugBank and Drugs.com, split into CRDs, PCRDs and NCRDs | not attempted | not attempted |
| Results: AUC 0.97±4e-4 on all 37,212 DDIs, PCRDs included | not attempted | not attempted |
| Table 1, All, CRDs | partly | 2 of 3 fields as printed |
| Table 1, All, NCRDs | agrees | 2 of 3 fields as printed, 1 more within noise |
| Results: recall 0.89 and precision 0.84 at the best F1, CRDs | partly | 1 of 4 fields as printed, 1 more within noise |
| Results: recall 0.93 and precision 0.88 at the best F1, NCRDs | agrees | 2 of 4 fields as printed, 2 more within noise |
| Table 1, chemically dissimilar drugs, CRDs | partly | 0 of 4 fields as printed, 1 more within noise |
| Table 1, chemically dissimilar drugs, NCRDs | agrees | 1 of 4 fields as printed, 2 more within noise; claims hold: c4 |
| Table 1, drugs sharing no targets (NCRDs, 164±3 drugs, AUC 0.93±0.01) | not attempted | not attempted |
| Table 1, drugs with no ATC available (394 and 815 drugs) | not attempted | not attempted |
| Table S1, single similarity measures, CRDs | partly | 2 of 16 fields as printed, 6 more within noise |
| Table S1, single similarity measures, NCRDs | partly | 11 of 16 fields as printed, 4 more within noise |
| Results: no single measure reaches the combined AUC; ligand similarity is the best (0.86, 0.88); removing one measure costs less than 0.02 | partly | 3 of 6 fields as printed |
| Table S4, ATC similarity excluded, CRDs | partly | 1 of 3 fields as printed, 1 more within noise |
| Table S4, ATC similarity excluded and drug target similarities excluded, NCRDs | partly | 3 of 6 fields as printed |
| Table S4, DrugBank and Drugs.com training sets; Results: overlap of each source's predictions with the other (10%, 25%, 32%, 18%) | not attempted | not attempted |
| Fig. S1, AUC against the Tanimoto cutoff, CRDs (with and without the ligand measure) | differs | 0 of 8 fields as printed |
| Fig. S1, AUC against the Tanimoto cutoff, NCRDs (with and without the ligand measure) | partly | 4 of 7 fields as printed, 1 paper errors |
| Results: without the ligand measure the non-redundant AUC changes by less than 0.01 | agrees | 2 of 2 fields as printed |
| Fig. S6, INDI against the naive predictor of each measure, CRDs | partly | 1 of 8 fields as printed, 3 more within noise |
| Fig. S6, INDI against the naive predictor of each measure, NCRDs | agrees | 8 of 8 fields as printed |
| Fig. S7, ROC curves of INDI and of chemical similarity, CRDs | partly | 0 of 12 fields as printed, 1 more within noise |
| Fig. S7, ROC curves of INDI and of GO similarity, NCRDs | agrees | 10 of 12 fields as printed, 2 more within noise |
| Results: the naive predictor has AUC below 0.6 for every measure; chemical similarity is its best for CRDs, GO similarity for NCRDs | partly | 2 of 3 fields as printed, 1 paper errors |
| Methods: a negative set twice the size changes the AUC by less than 1e-4 | differs | 0 of 2 fields as printed |
| Results: 14,698 predicted CRDs (1,781 involving drugs with no known interaction) | partly | 0 of 3 fields as printed, 1 more within noise |
| Results: 28,108 predicted NCRDs (3,208 involving drugs with no known interaction) | partly | 0 of 3 fields as printed, 1 more within noise |
| Supplement, section 2: 8% of the predicted CRDs are known NCRDs, not significant | differs | 0 of 2 fields as printed |
| Supplement, section 2: 5% of the predicted NCRDs are known CRDs (P = 5e-156) | partly | 1 of 2 fields as printed |
| Supplement, section 1: known against predicted CRD interactors per drug (Spearman 0.77, Pearson 0.79) | differs | 0 of 2 fields as printed |
| Supplement, section 1: known against predicted NCRD interactors per drug (Spearman 0.59, Pearson 0.48) | partly | 1 of 2 fields as printed |
| Table S2, the novel predicted CRDs and NCRDs (11,445 and 18,601) | exact | 2 of 2 fields as printed |
| Table S3, novel predictions in drug combinations (3 CRDs, 12 NCRDs, two 'generally avoid') | exact | 3 of 3 fields as printed |
| Table 2, AUC of each predicted recommendation; Table S5, validation P-values | not attempted | not attempted |
| Table 2, % of predictions per recommendation, recounted from Table S2 | partly | 8 of 14 fields as printed |
| Table S6, AUC and validation P-value of each predicted CYP | not attempted | not attempted |
| Table S6, % of predictions per CYP, recounted from Table S2 | partly | 1 of 7 fields as printed |
| Figs S2 to S4 and supplement section 1: interactors against indications, side effects and approval year | not attempted | not attempted |
| Fig. S5, P-values of the overlap with Drugs.com interactions against the cutoff | not attempted | not attempted |
| Results: overlap of the predictions with PCRDs (12%, 28%), with interactions mined from AERS (39%, 33%), tissue and co-morbidity validations | not attempted | not attempted |
| Results: known and predicted DDIs among 1,988 drug pairs over-reported in the FDA Adverse Event Reporting System | not attempted | not attempted |
| Results: severe DDIs in the chronic medications of 9,413 patients of the Rabin Medical Center, and their admissions | not attempted | not attempted |
| Results: known and predicted DDIs among the Drug Combination Database's combinations (12%, 19%, 6%, 13%) | not attempted | not attempted |
| Statements recomputed from the paper's own numbers and supplement | agrees | 18 of 18 statements recomputed from the paper's own numbers and supplement came back (output/supplement.json lists each) |
| Supplementary File S1: the CRD and NCRD matrices are in the drug order of the similarity matrices (a test of the archived data, not a result of the paper) | differs | 388 pairs are in both the CRD and the NCRD matrix (0 if both are in one drug order; 317±57 with the CRD drugs relabelled at random). Cross-validation AUC as given and relabelled: CRDs 0.7981 and 0.7715, NCRDs 0.9603 and 0.7543 |
| The authors' code | not attempted | not attempted |
| Python package indi_ddi and its tutorial | agrees | indi-ddi 0.1.0: wheel installed in a fresh environment and imported from it; tests 7 passed; tutorial 6 cells compared, 0 skipped (nondeterministic); TUTORIAL.md in sync |
<!--/RESULTS-SUMMARY-->

Verdicts compare our value with the paper's at its printed precision, then within the spread of our own
runs. Our means are over 10 runs of 10-fold cross validation, as the paper's.

**What came back: the NCRD half.** The cross-validation AUC (0.9602 against 0.96±6e-4), recall and
precision at the best F1 (0.931 and 0.883 against 0.93 and 0.88), every single-measure AUC of Table S1 but
one, the chemically dissimilar set of Table 1 (299.4 drugs and AUC 0.9455 against 301±3 and 0.95), all eight
bars of Fig. S6 and the twelve points read off the two NCRD curves of Fig. S7 (within ±0.005 or the spread
of our runs). The counts of the gold
standard, of Table S2 and of Table S3 come back exactly, and 18 statements recomputed from the paper's own
numbers hold.

**What did not: the CRD half, and why.** Our CRD AUC is 0.7987 against 0.93, and every CRD number follows
it. The likely cause is in the archived data: the CRD matrix of Supplementary File S1 does not behave like a
matrix in the drug order of the similarity matrices of the same file
([`alignment.json`](figure-reproduction/output/alignment.json)). The cause stays open in `results.json`,
because the test that would close it, a rerun on a correctly ordered matrix, cannot be made.

- When the drugs of the CRD matrix are relabelled at random, its cross-validation AUC stays at 0.7715±0.0096
  (0.7981 as given). The same relabelling takes the NCRD AUC from 0.9603 to 0.7543±0.0072.
- 388 drug pairs are in both the CRD and the NCRD matrix. The paper's classes are disjoint (the two drugs of
  a CRD share a CYP, those of an NCRD share none). Random relabelling gives 317±57 shared pairs.
- The interaction profiles of the CRD matrix correlate with none of the seven similarity measures by more
  than 3 standard deviations of the relabelled values (the largest, chemical similarity, is at 2.8); those
  of the NCRD matrix do with six.
- The chemically dissimilar CRD set has 198.5±2.5 drugs against the paper's 186±2.

A small signal remains in the CRD matrix as given (2.8 standard deviations above the relabelled AUC), and
we could not recover the order: no cyclic shift or reversal removes the shared pairs. That the CRD matrix
and not the NCRD matrix is out of order rests on the NCRD results coming back. So the paper's CRD results
are neither confirmed nor contradicted here; they cannot be tested with the supplement as archived.

Two numbers need care. Drawing the negative pairs from all 807 drugs raises our CRD AUC to 0.9271, close to
the printed 0.93. We do not count it as a match: with the CRD drugs relabelled at random that AUC is still
<!--WIDE-->0.9187±0.0037 (0.9298 as given in that test)<!--/WIDE-->, so it does not come from the similarity measures, and the same choice takes the NCRD AUC to
0.9689 (paper 0.96). And a score that uses no similarity at all, the product of the two drugs' numbers of
known interactions, has an AUC of <!--DEGREE-->0.9043 for CRDs and 0.8868 for NCRDs<!--/DEGREE--> on these matrices.

**Smaller gaps.** Three NCRD AUCs sit just above the printed ones (chemical alone 0.8774 against 0.87,
without ATC 0.9465 against 0.94, without the target measures 0.9567 against 0.95). Our run predicts 29,298
NCRDs against 28,108. The green "NCRDs" line of Fig. S1 reads 0.890 at Tanimoto 0.5, where the paper's own
Table 1 prints 0.95 for that set; ours is 0.9455, and the line's other three points are 0.02 to 0.04 below
ours. The percentages of Table 2 and Table S6, recounted from
Table S2, come back in 8 of 14 and 1 of 7 cells. Each cause, with the hypotheses tested, is in
`results.json`.

**A setting found by search.** The paper says, for the prediction step, that the negative set is made of
drugs with known DDIs. For the cross validation we draw the negative pairs among the drugs that have a known
interaction of the same type (671 drugs for NCRDs). Of the three sets we tried, this one brings our seven
naive NCRD AUCs closest to the values read off Fig. S6 (largest gap 0.001).

<!--CLAIMS-LINE-->The NCRD claim holds: our cross-validation AUC is 0.9602 (paper 0.96). The CRD claim does not hold in our run, 0.7987 (paper 0.93), but the run cannot test it: the CRD matrix of the supplement does not behave like a matrix in the drug order of its similarity matrices. Of the other three claims, on single measures, on chemically dissimilar drugs and on the naive predictor, 2 hold in our run; for CRDs they rest on the same matrix.<!--/CLAIMS-LINE-->

## Is the software lost?

Checked on 2026-12-30. The authors' code is not public; nothing found replaces it.

- The paper gives one link, `http://www.cs.tau.ac.il/~bnet/software/INDI`. Port 80 of that host refuses
  connections, but <https://www.cs.tau.ac.il/~bnet/software/INDI/> answers. It is a static page, last
  modified in August 2012, with a form that looks up precomputed predictions for drugs the visitor names,
  its instructions and its terms of use. It offers no code and no data download. We did not submit the
  form: it asks the visitor to accept terms of use, and its target, a CGI script, answered a plain request
  with a firewall's rejection page.
- The directory above it lists two tools, INDI and a Cytoscape plugin. The lab's software page lists other
  tools and the paper's PDF, no INDI code.
- CRAN, Bioconductor, PyPI, bio.tools and GitHub hold nothing of INDI under this name; the first author's
  GitHub account holds two repositories for another project.
- Of 160 papers that cite it (Europe PMC), three mention INDI next to code terms; none hosts or
  reimplements the authors' code.
- The Wayback Machine holds five captures under that address (2014 to 2023): the form page, two images,
  the instructions and the terms. No code, no data, no result page. The service had answered 429 to this
  machine earlier that day, so we made one listing and no further queries.
- The supplement holds data only: Supplementary File S1 (the nine matrices), Tables S2 and S3 and the
  Supplementary Information PDF.

## What the supplement does not hold

- The drug names behind the blinded IDs, so no later release of DrugBank, SIDER, DCDB or AERS can be joined
  to the matrices.
- The potential CYP-related interactions (PCRDs; 18,261 over all 1,227 drugs), the recommendation and the CYPs of each known
  interaction, and the source of each interaction (DrugBank or Drugs.com). Tables 2, S4 (source rows), S5
  and S6 and Figs 3 and S5 need them.
- The drug targets, indications and approval years (Table 1's target row, Figs S2 to S4), and the extended
  drug set without ATC codes.
- The patient records of the Rabin Medical Center. They were never public, and this reproduction does not
  ask for them.

Kept local and gitignored: `sources/` (the paper, its PDF, XML and supplement), `work/` (exploration runs)
and `.venv/`.
