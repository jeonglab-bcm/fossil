# PMC4168973 figure reproduction

Huang, Yee, Ching, Yu and Garmire (2014), every table, figure and number with computed results:
Table 1, Figs 1 and 3 to 6, Tables 2 and 3, Figs S1 to S4 and the claims of the text, from the
R package `pdscox` ([`../package`](../package)), which rebuilds the paper's lost pipeline from its
text. The paper is CC BY 4.0; `published/` holds its figures for comparison (see
[`../README.md`](../README.md)).

## Results

<!-- full table from ../results.json (check_results.py --markdown); do not edit by hand -->
<!--RESULTS-TABLE-->
1 exact, 13 agrees, 22 partly, 6 inconclusive, 12 differs, 7 not attempted; 39 open causes.

| Item | Verdict | Measure | Why |
| --- | --- | --- | --- |
| Table 1, training set (Miller) | partly | 39 of 40 fields as printed, 5 paper errors | One field is off by one digit: the mean relapse-free survival is 8.16754 years, which rounds to 8.168; the paper prints 8.167. The printed value is ours only if it was cut off rather than rounded, and the paper rounds the other sets' means (Ivshina 7.14181 is printed 7.142). Everything else of the column is as printed, after the swapped PgR rows and one percentage that no denominator gives. |
| Table 1, test set 1 (Pawitan) | agrees | 14 of 14 fields as printed | Assumed: Pawitan's relapse-free time is the earlier of SURV_RELAPSE and SURV_DEATH (GSE1456); the event is RELAPSE |
| Table 1, test set 2 (Ivshina) | partly | 37 of 40 fields as printed | Two size counts differ and no reading of the class boundaries gives all four: the paper prints 14, 95, 129 and 10 tumours (248 of 249) for under 10, 10 to 20, 20 to 50 and over 50 mm. With a 50 mm tumour counted as over 50 the last three are ours (15, 95, 129, 10), but that rule contradicts the Miller column, where the three 50 mm tumours are in no class (13, 92, 123, 5 of 236), and the pipeline uses Miller's rule for all sets (15, 95, 129, 6). Under 10 mm we count 15 under every rule; the printed 14 leaves one tumour out. |
| Table 1, test set 3 (Desmedt) | partly | 29 of 30 fields as printed | The largest Desmedt tumour measures 50 mm; the paper's one tumour over 50 mm is it, so here 50 mm counts as over 50, as it does for Ivshina. For Miller it does not (its three 50 mm tumours are in no class), and the pipeline uses Miller's rule for all sets. The paper applies two rules. |
| Fig. 1A, PAM50 heatmap | not attempted | not attempted | The heatmap's gene scaling, palette and ordering are not given; its one testable number, the chi-square p of its two patient clusters against relapse, is item fig1.A.pam50_groups. |
| Fig. 1A, chi-square p of ER, PG, p53, grade and LN against relapse (Miller) | agrees | 5 of 5 fields as printed | Assumed: Miller's relapse-free survival, ER, PgR, size, grade, node and age from Bioconductor breastCancerUPP 1.40.0; p53 status from the GSE4922 clinical file (same Uppsala tumours) |
| Fig. 1A and text, chi-square p of the two PAM50 clusters against relapse | differs | 0 of 1 fields as printed | No clustering of the Miller tumours on the PAM50 genes that we tried reaches the printed p (best 0.011 against 7.46e-5; the pipeline's, complete linkage on Euclidean distance, gives 1); the paper does not say how it clustered or which PAM50 genes it used (41 of 50 are on our gene list). |
| Fig. 1B to E and text, log-rank p of LN, grade, p53, size, ER and PG (Miller) | agrees | 6 of 6 fields as printed | Assumed: Miller's relapse-free survival, ER, PgR, size, grade, node and age from Bioconductor breastCancerUPP 1.40.0; p53 status from the GSE4922 clinical file (same Uppsala tumours); Two Miller patients have a relapse status (one relapse, one censored) but no relapse time in breastCancerUPP; their time is 0; The 'Wilcoxon log-rank test' is survival::survdiff with rho = 0 (the log-rank test); Fig. 1E's three size groups are below 21 mm, 21 to below 35 mm, and 35 mm or more; the panel's legend prints 21 and 42 mm |
| Fig. 1B, Kaplan-Meier by lymph node status | agrees | 97.90% within 2 px (pass 90.0%, best control 78.7%) | Assumed: Miller's relapse-free survival, ER, PgR, size, grade, node and age from Bioconductor breastCancerUPP 1.40.0; p53 status from the GSE4922 clinical file (same Uppsala tumours); Two Miller patients have a relapse status (one relapse, one censored) but no relapse time in breastCancerUPP; their time is 0 |
| Fig. 1C, Kaplan-Meier by grade | agrees | 96.16% within 2 px (pass 90.0%, best control 77.6%) | Assumed: Miller's relapse-free survival, ER, PgR, size, grade, node and age from Bioconductor breastCancerUPP 1.40.0; p53 status from the GSE4922 clinical file (same Uppsala tumours); Two Miller patients have a relapse status (one relapse, one censored) but no relapse time in breastCancerUPP; their time is 0 |
| Fig. 1D, Kaplan-Meier by p53 status | agrees | 98.37% within 2 px (pass 90.0%, best control 79.7%) | Assumed: Miller's relapse-free survival, ER, PgR, size, grade, node and age from Bioconductor breastCancerUPP 1.40.0; p53 status from the GSE4922 clinical file (same Uppsala tumours); Two Miller patients have a relapse status (one relapse, one censored) but no relapse time in breastCancerUPP; their time is 0 |
| Fig. 1E, Kaplan-Meier by tumour size | agrees | 96.72% within 2 px (pass 90.0%, best control 77.1%) | Assumed: Miller's relapse-free survival, ER, PgR, size, grade, node and age from Bioconductor breastCancerUPP 1.40.0; p53 status from the GSE4922 clinical file (same Uppsala tumours); Two Miller patients have a relapse status (one relapse, one censored) but no relapse time in breastCancerUPP; their time is 0; Fig. 1E's three size groups are below 21 mm, 21 to below 35 mm, and 35 mm or more; the panel's legend prints 21 and 42 mm |
| Fig. 2, workflow of the model | not attempted | not attempted | A diagram of the four steps of the method; it is the structure of the package pdscox. |
| Fig. 3, heatmap of the 15 selected pathways | not attempted | not attempted | The heatmap's scaling, palette and ordering are not given; its testable numbers are in item fig3.values. |
| Fig. 3, chi-square p of ER, PG, p53, grade and LN against relapse (more digits) | agrees | 5 of 5 fields as printed | Assumed: Miller's relapse-free survival, ER, PgR, size, grade, node and age from Bioconductor breastCancerUPP 1.40.0; p53 status from the GSE4922 clinical file (same Uppsala tumours) |
| Fig. 3 and text, PDS clusters against relapse and median-PDS correlation | differs | 0 of 3 fields as printed | None of the three numbers comes back. On our scores of the paper's 15 pathways the two clusters are not associated with relapse (p 0.23, printed 1.99e-6) and the median score hardly correlates with it (0.047, printed 0.17), because our pathway scores are not the paper's (table2.genomic_univariate). The median PAM50 expression correlates with relapse at 0.170, not the printed 0.08, on data that do not depend on the pathway scores, and no variant of that number gives 0.08. So on our run the paper's comparison turns round for its 15 pathways (0.047 against 0.170); for the pathways our own model selects the correlation is 0.157 and the cluster p 1.9e-4. The paper's conclusion from these numbers holds in part on our run (claims). |
| Table 2, pathway-based genomic model: pathways and coefficients | partly | 3 of 30 fields as printed | Our LASSO keeps 9 pathways at penalty 3, 3 of them the paper's (SRCRPTP, RARRXR, IL5); the paper keeps 15. The selection follows from the scores, and our pathway scores are not the paper's (table2.genomic_univariate). The paper's coefficients applied to our scores give Miller p 2.3e-4 and AUC 0.66 (printed 6.25e-12 and 0.80). |
| Table 2, univariate Cox p of the 15 pathways on our scores | differs | 0 of 15 fields as printed | Our pathway scores are not the paper's: none of the 15 univariate Cox p-values of Table 2 comes back as printed. On our scores 7 of the 15 pathways have p below 0.05, 4 are within a factor of ten of the printed p, and 11 are more than ten times weaker (VIP, LYSOSOME, AKAP13 and LINOLEIC ACID, printed 2e-6 to 4e-3, have p 0.5 to 0.8). The scoring is deterministic, and no preprocessing we tried brings the pathways back. The nearest is a reference group of non-relapse patients, which would leak the outcome into the scores; it moves most of the 15 towards the printed values but not onto them. The cause is open. |
| Table 2, clinical model: features and coefficients | agrees | 9 of 9 fields as printed | Assumed: Miller's relapse-free survival, ER, PgR, size, grade, node and age from Bioconductor breastCancerUPP 1.40.0; p53 status from the GSE4922 clinical file (same Uppsala tumours); Two Miller patients have a relapse status (one relapse, one censored) but no relapse time in breastCancerUPP; their time is 0; The clinical and combined models are fitted and evaluated on the patients without a missing clinical feature (222 of Miller's 236: ER unknown 4, grade 2, lymph node 9; 237 of Ivshina's 249); seven clinical features enter the model (ER, PgR, p53, grade, lymph node, size in mm, age); The combined penalty is rounded to an integer, in every model |
| Table 2, univariate Cox p of LN, size, grade and p53 | agrees | 4 of 4 fields as printed | Assumed: Miller's relapse-free survival, ER, PgR, size, grade, node and age from Bioconductor breastCancerUPP 1.40.0; p53 status from the GSE4922 clinical file (same Uppsala tumours); Two Miller patients have a relapse status (one relapse, one censored) but no relapse time in breastCancerUPP; their time is 0 |
| Table 2 and text, combined model: pathways kept and clinical features | partly | 4 of 5 fields as printed | Lymph node and size are kept and grade and p53 are not, as in the paper; 4 of our 9 genomic pathways are kept (paper: 10 of 15). The pathway count follows from our genomic model (table2.genomic), and our pathway scores are not the paper's (table2.genomic_univariate). |
| Fig. 4 and text, log-rank p and AUC of the genomic model on the four sets | partly | 1 of 8 fields as printed | The model is fitted on our pathway scores, and our pathway scores are not the paper's (table2.genomic_univariate): it keeps 9 pathways, not 15. It reaches Miller p 1.7e-8 and AUC 0.75 (printed 6.25e-12, 0.80), Pawitan 0.0044 and 0.65 (3.91e-5, 0.73), Ivshina 2.8e-8 and 0.67 (1.52e-4, 0.67) and Desmedt 0.49 and 0.57 (3.73e-4, 0.65); only Ivshina's AUC is as printed. Every resample of the cross-validation runs gives the same integer penalty, so these values have no noise band. Ivshina is not an independent test set: 232 of its 249 arrays are Miller's (GSE4922 re-deposits GSE3494's arrays), which may be why it is the only test set where we do better than printed. |
| Fig. 4A, training set (Miller) | partly | 42.20% within 2 px (pass 90.0%, best control 37.6%) | The curves follow our model, not the paper's; see fig4.values. |
| Fig. 4B, test set 1 (Pawitan) | partly | 33.08% within 2 px (pass 90.0%, best control 31.9%) | The curves follow our model, not the paper's; see fig4.values. |
| Fig. 4C, test set 2 (Ivshina) | inconclusive | 24.22% within 2 px (pass 90.0%, best control 27.4%) | The curves follow our model, not the paper's; see fig4.values. |
| Fig. 4D, test set 3 (Desmedt) | inconclusive | 7.07% within 2 px (pass 90.0%, best control 13.6%) | The curves follow our model, not the paper's; see fig4.values. |
| Fig. 4E, ROC curves of the genomic model | partly | 11.26% within 2 px (pass 90.0%, best control 10.9%) | The four ROC curves follow our model, not the paper's; see fig4.values. The bars of the inset are redrawn at our AUCs. |
| Fig. S1 and text, AUC falls as fewer pathways are kept | differs | median AUC 1/2 0.718, 1/4 0.720, 1/8 0.709, 1/16 0.708; 1/2 against 1/4 t-test p 0.184; AUC range 0.664 to 0.850 (paper: decreasing, p < 0.05, 0.69 to 0.81) | With 1/2 to 1/16 of the pathways the median AUC stays at 0.71 to 0.72 (0.718, 0.720, 0.709, 0.708; 1/2 against 1/4: t-test p 0.18) instead of falling clearly, and single draws range from 0.66 to 0.85 (paper: 0.69 to 0.81). Our models keep few pathways whatever the input, and our pathway scores are not the paper's (table2.genomic_univariate). How many of the full model's 9 pathways a draw happens to contain explains little of its AUC (Spearman correlation 0.31 over the 72 draws; within the fractions 0.43, 0.25, 0.02 and 0.49), so that is not the explanation. |
| Fig. S1, boxplots of the AUC with 1/2 to 1/16 of the pathways | not attempted | not attempted | Not drawn against the published picture: a boxplot of 18 simulations per fraction, whose pathway draws the paper does not give, has no point of ours that should fall on a published one. What the figure shows is compared as numbers in figS1.claim (medians, range, t-test); read off the published boxes the medians are about 0.76, 0.73, 0.72 and 0.72, ours 0.72, 0.72, 0.71 and 0.71. |
| Fig. 5 and text, log-rank p and AUC of the gene- and pathway-based models | partly | 0 of 16 fields as printed, 1 more within noise | The pathway models are fitted on our pathway scores, and our pathway scores are not the paper's (table2.genomic_univariate); the gene models on our gene values, which lack the paper's batch correction. Desmedt has almost no relapse signal in our hands: no pathway has univariate p below 0.008 and no gene below 3.4e-5 (of 7,455 expressed), so cross-validation picks a penalty (pathways 4.7 to 6.2, genes 47 to 79) that keeps nothing: both Desmedt models are empty, every patient is lower risk and there is no p-value. The paper's Desmedt pathway result (p 5.12e-36, AUC 0.92 on 198 patients) is close to what a penalty near 1 gives in-sample: 77 pathways, p 2.8e-37, AUC 0.94. A reference group of non-relapse patients does not explain it either: scored that way, cross-validation still keeps no Desmedt pathway (experiments/pds_pooled_reference.txt). |
| Fig. 5A, Miller gene-based model | inconclusive | 58.24% within 2 px (pass 90.0%, best control 76.8%) | The curves follow our model, not the paper's; see fig5.values. |
| Fig. 5B, Miller pathway-based model | partly | 66.37% within 2 px (pass 90.0%, best control 51.7%) | The curves follow our model, not the paper's; see fig5.values. |
| Fig. 5C, Pawitan gene-based model | partly | 56.01% within 2 px (pass 90.0%, best control 49.7%) | The curves follow our model, not the paper's; see fig5.values. |
| Fig. 5D, Pawitan pathway-based model | partly | 56.43% within 2 px (pass 90.0%, best control 51.9%) | The curves follow our model, not the paper's; see fig5.values. |
| Fig. 5E, Ivshina gene-based model | inconclusive | 15.51% within 2 px (pass 90.0%, best control 35.0%) | The curves follow our model, not the paper's; see fig5.values. |
| Fig. 5F, Ivshina pathway-based model | partly | 62.48% within 2 px (pass 90.0%, best control 56.7%) | The curves follow our model, not the paper's; see fig5.values. |
| Fig. 5G, Desmedt gene-based model | differs | 0.69% within 2 px (pass 90.0%, best control 6.9%) | Our Desmedt gene-based model keeps no feature, so ours is one curve of all 198 patients and the published panel's two risk groups have no counterpart; see fig5.values. The control that draws the other model of the same set is left out: both Desmedt models are empty and their curves are the same pixels. |
| Fig. 5H, Desmedt pathway-based model | differs | 0.85% within 2 px (pass 90.0%, best control 27.9%) | Our Desmedt pathway-based model keeps no feature, so ours is one curve of all 198 patients and the published panel's two risk groups have no counterpart; see fig5.values. The control that draws the other model of the same set is left out: both Desmedt models are empty and their curves are the same pixels. |
| Fig. 5I, ROC curves of the gene- and pathway-based models | partly | 7.89% within 2 px (pass 90.0%, best control 6.2%) | Eight ROC curves, read by colour (data set) and line type (model). They follow our models, not the paper's; see fig5.values. Both Desmedt models are empty, so their curves are the diagonal. The bars of the inset are redrawn at our AUCs. |
| Text: pathway-based models beat gene-based models on all four sets | differs | pathway-based better than gene-based (lower p and higher AUC) in 1 of 4 sets: pawitan | On our scores the pathway model has the lower p and the higher AUC on 1 of the 4 sets (Pawitan); on Miller it has the higher AUC but the higher p, on Ivshina the gene model wins, and on Desmedt neither model keeps a feature. See fig5.values. |
| Fig. S2: LOOCV, pathway-based above gene-based on all four sets (t-test p < 0.001) | differs | LOOCV: pathway-based above gene-based with t-test p < 0.001 for both p and AUC in 2 of 4 sets | Leave-one-out without refitting puts the pathway model above the gene model for both p and AUC on 2 of the 4 sets (Miller, Pawitan); on Ivshina the gene model is above, and Desmedt has no model. See fig5.values. |
| Fig. S2, boxplots of the leave-one-out p-values and AUCs, gene- against pathway-based | not attempted | not attempted | Not drawn against the published picture: boxplots of leave-one-out runs of models that are not the paper's (fig5.values). What the figure shows, pathway-based above gene-based on all four sets, is compared in figS2.claim. |
| Fig. S3 and text, NKI70 on the training set: log-rank p and AUC | differs | 0 of 2 fields as printed | Neither number is as printed: our NKI70 log-rank p is 0.0076 against 2.58e-3 and the AUC 0.637 against 0.62. NKI70 has no random step, so there is no noise band. Of 24 variants of the score (Spearman or Pearson, genes standardized or not, cutoffs -0.5 to 0) 0 give the printed p and 0 give both numbers; the nearest p is 0.0024 (Pearson, cutoff -0.3). The paper does not give its gene mapping, correlation or cutoff. Its conclusion, that the pathway model does better than NKI70 on the training set, holds on our run. |
| Fig. S3, ROC of NKI70 and the pathway-based model | inconclusive | 15.38% within 2 px (pass 90.0%, best control 15.8%) | The NKI70 curve is ours and its numbers are near but not as printed (figS3.nki70); the pathway-model curve follows our model, not the paper's; see fig4.values. |
| Fig. 6 and text, log-rank p and AUC of the genomic, combined and clinical models | partly | 3 of 12 fields as printed | The clinical model is the paper's: its coefficients are Table 2's to six decimals (table2.clinical), its Miller curves are Fig. 6E's (99.7% within 2 px) and both its AUCs are as printed (0.741 and 0.652 against 0.74 and 0.65). Its two p-values are not: on Miller the log-rank p of those curves is 8.6e-11, printed 2.21e-10, and on Ivshina 1.6e-5, printed 2.7e-3; we did not find the test or the Ivshina patients that give the printed values. The genomic and combined models are fitted on our pathway scores, and our pathway scores are not the paper's (table2.genomic_univariate): none of their eight values is as printed (Miller genomic p 1.7e-8 against 6.25e-12, combined 2.4e-17 against 1.88e-24; on Ivshina, whose arrays are mostly Miller's, both p-values are smaller than printed). |
| Fig. 6A, Miller genomic model | partly | 43.12% within 2 px (pass 90.0%, best control 38.1%) | The curves follow our model, not the paper's; see fig6.values. |
| Fig. 6B, Ivshina genomic model | inconclusive | 22.65% within 2 px (pass 90.0%, best control 27.1%) | The curves follow our model, not the paper's; see fig6.values. |
| Fig. 6C, Miller combined model | partly | 34.71% within 2 px (pass 90.0%, best control 31.8%) | The curves follow our model, not the paper's; see fig6.values. |
| Fig. 6D, Ivshina combined model | partly | 45.65% within 2 px (pass 90.0%, best control 42.4%) | The curves follow our model, not the paper's; see fig6.values. |
| Fig. 6E, Miller clinical model | agrees | 99.68% within 2 px (pass 90.0%, best control 80.2%) | Assumed: Miller's relapse-free survival, ER, PgR, size, grade, node and age from Bioconductor breastCancerUPP 1.40.0; p53 status from the GSE4922 clinical file (same Uppsala tumours); Two Miller patients have a relapse status (one relapse, one censored) but no relapse time in breastCancerUPP; their time is 0; The combined penalty is rounded to an integer, in every model; The clinical and combined models are fitted and evaluated on the patients without a missing clinical feature (222 of Miller's 236: ER unknown 4, grade 2, lymph node 9; 237 of Ivshina's 249); seven clinical features enter the model (ER, PgR, p53, grade, lymph node, size in mm, age) |
| Fig. 6F, Ivshina clinical model | partly | 28.74% within 2 px (pass 90.0%, best control 24.2%) | The clinical model is the paper's (table2.clinical, fig6.E), but its Ivshina risk groups are not the published ones: our log-rank p is 1.6e-5 against 2.7e-3. How the paper applied the model to Ivshina (which patients, which scaling of the features, which cutoff) is not given; see fig6.values. |
| Fig. 6G, ROC curves of the three models | partly | 17.23% within 2 px (pass 90.0%, best control 11.8%) | Six ROC curves, read by colour (data set) and line type (model). The clinical model's curves are ours and the paper's; the genomic and combined models follow our pathway scores, not the paper's; see fig6.values. The bars of the inset are redrawn at our AUCs. |
| Text: combined beats genomic beats clinical, on Miller and Ivshina | differs | combined, then genomic, then clinical, by AUC and by log-rank p (as the paper's Fig. 6 has it): miller by AUC yes, by p no; ivshina by AUC yes, by p yes | On our run the order combined, genomic, clinical holds by AUC on both sets but by log-rank p only on Ivshina (miller by AUC yes, by p no; ivshina by AUC yes, by p yes). Miller: AUC 0.804, 0.747, 0.741; p 2.4e-17, 1.7e-8, 8.6e-11. Ivshina: AUC 0.701, 0.673, 0.652; p 4.4e-10, 2.8e-8, 1.6e-5. The clinical model is the paper's, and on Miller it beats our genomic model by p; even the AUC order on Miller rests on the rounding of the penalty (at the unrounded penalty the genomic model's AUC is 0.733). Our genomic model is weaker than the paper's because our pathway scores are not the paper's (table2.genomic_univariate); see fig6.values. |
| Fig. S4: LOOCV, combined above pathway above clinical (t-test p < 0.001) | differs | LOOCV: combined above pathway above clinical, for the AUC and for -log10 p, each with t-test p < 0.001 (the two panels of Fig. S4): miller by AUC yes, by p no; ivshina by AUC yes, by p yes | As text.fig6_claim (miller by AUC yes, by p no; ivshina by AUC yes, by p yes). Leave-one-out medians of the AUC: Miller combined 0.804, pathway 0.746, clinical 0.740; Ivshina 0.700, 0.673, 0.652. Of -log10 p: Miller 14.8, 8.1, 10.6; Ivshina 8.7, 4.7, 4.4. |
| Fig. S4, boxplots of the leave-one-out p-values and AUCs, genomic, clinical and combined | not attempted | not attempted | Not drawn against the published picture: boxplots of leave-one-out runs, two of whose three models are not the paper's (fig6.values). What the figure shows, combined above pathway above clinical, is compared in figS4.claim. |
| Table 3, genomic-model counts and weighted counts of the top 30 genes | agrees | 60 of 60 fields as printed | Assumed: A gene's weighted count is the sum of exp(coefficient) of the Table 2 pathways that contain it, compared within 1e-5 |
| Table 3, combined-model counts and weighted counts, and the 265 shared genes | not attempted | not attempted | The combined model's hazard ratios are not printed, and its gene counts are higher than its 10 starred pathways can give, so the columns cannot be rebuilt; our combined model differs as well (table2.combined). |
| Discussion: genes covered by the 403 pathways and expressed | partly | 4 of 5 fields as printed | Four of the five counts hold once the cutoff is read on a log2 scale: 403 pathways, 5555 genes in them (paper: over 4500), 3559 of them expressed (over 3200) and 10,106 expressed genes on the array (over 10,000). The fifth does not: we count 12,502 genes on U133A, not 'over 14,000'; with every gene of a multi-gene probe 13,299. Affymetrix describes the array as about 14,500 genes, which may be where the paper's number comes from. |
| Statements of the text against the paper's own tables and figure titles | exact | 9 of 9 fields as printed, 7 paper errors |  |
| Text: the main claims on our run (test p < 0.0005, average test AUC 0.68, combined 3 orders better) | differs | 0 of 3 fields as printed | Follows from fig4.values and fig6.values: Desmedt's p is 0.49, the average test AUC is 0.63, and on Ivshina the combined model's p is 1.8 orders of magnitude below the genomic model's, short of 3 (below the clinical model's: 4.5; on Miller 8.8 and 6.6). |
| R package pdscox and its tutorial | agrees | R package pdscox: R CMD check OK; tests 23 passed, 0 failed, 0 skipped; tutorial rendering equals the committed TUTORIAL.md (figures by name) |  |
<!--/RESULTS-TABLE-->

<!-- from results_notes.json, numbers filled from the outputs (update_readmes.py); do not edit by hand -->
<!--RESULTS-PROSE-->
The paper's conclusions on our run: the genomic model separates the risk groups of Pawitan (p 0.0044) and Ivshina (2.8e-8) but not Desmedt (0.49); the pathway model beats the gene model on 1 of 4 sets (Pawitan); the combined model has the highest AUC and the lowest p on both sets (Miller 0.80 against 0.75 genomic and 0.74 clinical; Ivshina 0.70, 0.67, 0.65), and its p is three orders of magnitude below both single models on Miller but only 1.8 orders below the genomic model on Ivshina. Ivshina is not an independent test set: 232 of its 249 arrays are Miller's.
<!--/RESULTS-PROSE-->

## What the code does, against the paper

| Paper | Here |
| --- | --- |
| Four GEO series of HG-U133A arrays: GSE3494 (Miller, training, 236 patients), GSE1456 (Pawitan, 159), GSE4922 (Ivshina, 249), GSE7390 (Desmedt, 198) | The series matrices as deposited (MAS5; Miller, Pawitan and Ivshina hold natural logs, Desmedt log2, and the pipeline uses the values as they are); Miller's clinical data from Bioconductor breastCancerUPP 1.40.0 (GEO has none), p53 from the GSE4922 clinical file; the 236 are the tumours with a relapse status there |
| Probes to Gene IDs with biomaRt through RefSeq; geometric mean of a gene's log2 probes | GEO's GPL96 annotation (gene symbols, probes of several genes left out); geometric mean of the log2 probes |
| limma normalization of each data set; CONOR "with the Bayesian method" across data sets | limma quantile normalization of each data set; no CONOR, because pathifier standardizes every gene within each data set, which cancels any per-gene batch shift |
| 403 KEGG and BioCarta gene sets from GSEA | MSigDB v6.0 c2.cp.kegg (186) and c2.cp.biocarta (217), symbols |
| pathifier PDS | pathifier 1.40.0, defaults, no normal samples (none of the sets has any), each data set on its own; each score turned to rise with its genes' expression |
| Cox model with an L1 penalty (penalized), lambda chosen by likelihood cross-validation over 250 simulations | 250 runs of `penalized::optL1` with 10 random folds; the median of the 250 optimal lambdas, rounded to an integer (found by search: Table 2's clinical coefficients come back at exactly 8); `penalized` at that lambda |
| PI = log hazard ratio; higher risk above the training 3rd quartile, applied to every test set | the same |
| "Wilcoxon log-rank test" | `survival::survdiff`, rho = 0 (rho = 1 does not give Fig. 1's p-values; rho = 0 does) |
| ROC curves and AUC of the PI against relapse | AUC of the PI against the relapse status |
| Gene-based models: the same without PDS, trained on each set, cutoff at the set's relapse ratio (Fig. 5) | all 12,502 genes as prepared (not normalized, not batch-corrected; `experiments/gene_models_batch.txt` shows what ComBat changes), the same LASSO, cutoff at the set's relapse share |
| Clinical and combined models, features and PDS standardized | ER, PgR, p53, grade, LN, size (mm) and age on the patients without a missing value (222 of Miller's 236, found by search; p53 unknown counts as wild type), standardized within each set; combined: standardized PDS of all pathways plus these, on the same patients |
| 1/2 to 1/16 of the pathways, 18 draws each (Fig. S1) | the same draws of pathways (seed 20140929) on the training PDS; 25 cross-validation runs per model, not 250 |
| LOOCV: leave one out, reset the cutoff to the remaining relapse ratio (Figs S2, S4) | the same, without refitting |
| NKI70: correlation with the good-prognosis profile, as van de Vijver et al. | genefu's `sig.gene70` profile (35 of the 70 genes are on our gene list), Spearman correlation of the standardized genes, poor when -correlation >= -0.3; AUC of the continuous score |

## Layout

| Path | Content |
| --- | --- |
| `main.nf`, `nextflow.config` | The pipeline. |
| `requirements.txt`, `pipeline/install_r.sh` | Pinned Python packages; R 4.3.3 and the R packages at fixed Ubuntu 24.04 versions, pathifier 1.40.0 and penalized 0.9-53 from their source tarballs. |
| `results_notes.json` | Labels, sources, assumptions and causes, written by hand; merged with the computed numbers into `../results.json`. |
| `pipeline/fetch_inputs.sh` | Downloads with SHA-256 checks: the four GEO series matrices, the GSE4922 clinical file, the GPL96 annotation, MSigDB v6.0 KEGG and BioCarta sets, breastCancerUPP 1.40.0 and genefu 2.34.0 (Bioconductor 3.18). |
| `pipeline/prepare_data.R` | The four data sets (genes by samples, clinical table), the gene sets, the PAM50 genes; `datasets.json`. |
| `pipeline/pds.R` | Pathway deregulation scores of one data set; `output/pds/<set>.csv`. |
| `pipeline/clinical.R` | Table 1, the Fig. 1 tests and curves, Table 2's univariate clinical p-values; `output/clinical.json`. |
| `pipeline/models.R` | The genomic, clinical and combined models, the per-set models of Fig. 5, LOOCV, the subsampling of Fig. S1 and NKI70; `output/models.json`, `output/models/lambdas.json`, `output/curves/`. |
| `pipeline/table3.R` | Table 3's genomic columns and the coverage numbers of the Discussion; `output/table3.json`. |
| `pipeline/score_figures.py`, `pipeline/panels.json` | Every Kaplan-Meier and ROC panel: our curves drawn on the published pixel grid (placed from the published tick marks), scored two ways within 2 px against the published curves, with controls; `output/fig*_ours.png`, `output/fig*_overlay.png`, `output/pixel_scores.json`. |
| `pipeline/compare.py`, `pipeline/paper_values.json` | Our values against the paper's (typed from the paper) at the printed digits, with the measured spread of the cross-validation where there is one; the paper's five conclusions tested on our run; the text's statements against the paper's own numbers. |
| `pipeline/build_results.py`, `pipeline/check_results.py`, `pipeline/facts.py` | `../results.json` and its verdicts; the numbers quoted in the notes' prose are filled in from the outputs. |
| `pipeline/check_r_package.sh` | `R CMD build`, `R CMD check`, tutorial render compared with the committed `TUTORIAL.md`. |
| `pipeline/build_page.py`, `pipeline/page_template.html` | The results page (`site/PMC4168973/index.html`). |
| `pipeline/check_rerun.py`, `pipeline/check_reproduction.py`, `pipeline/compare_runs.py` | The checks against the committed outputs. |
| `pipeline/make_results_check.py`, `results.json` | The repository's results-check file (`tools/check_results.py`). |
| `pipeline/update_readmes.py` | The generated parts of the READMEs and the front-page verdict. |
| `experiments/` | One-off tests of causes, each a script with its output; not run by the pipeline. |
| `output/` | Everything the pipeline writes, committed. |

## Run

From the repository root, on Ubuntu 24.04 with Java 21 and Nextflow 26.04.3:

```bash
bash PMC4168973/figure-reproduction/pipeline/install_r.sh
```

```bash
pip install -r PMC4168973/figure-reproduction/requirements.txt
```

```bash
nextflow run PMC4168973/figure-reproduction/main.nf --outdir results
```

The default run (the CI run of `.github/workflows/reproduce-pmc4168973.yml`) rescores 4 of the 403
pathways in each data set and reruns the first 2 cross-validation runs of every model (the first
model of each Fig. S1 fraction), checks that they equal the committed ones, and fits every model
from the committed scores and penalties. `--full` scores every pathway and runs every
cross-validation run and builds everything from the fresh run: about 9 hours on 4 cores (pathway
scores about 7 hours, the gene models' cross-validations 1.3 hours), longer than a GitHub-hosted job
may run, so it is run locally:

```bash
nextflow run PMC4168973/figure-reproduction/main.nf --outdir results --full
```

## Pipeline steps

1. `FETCH`: download the inputs and check their SHA-256.
2. `INSTALL`: install `pdscox` from `../package` into the run's own library.
3. `PREPARE`: the four data sets, the gene sets, `datasets.json`.
4. `PDS`: the rescored pathways (or every pathway with `--full`).
5. `CLINICAL`, `MODELS`, `TABLE3`: Table 1 and Fig. 1; every model; Table 3 and the coverage.
6. `RERUN_CHECK`: the rescored pathways and the rerun cross-validation runs must equal the committed ones.
7. `COMPARE`: renders, overlays, pixel scores and the comparison with the paper.
8. `PACKAGE`: the R package checks.
9. `RESULTS`, `PAGE`: `results.json` with computed verdicts; the results page and `report.md`.
10. `CHECK`: `check_results.py`, the verdicts against the committed `../results.json`, and
    `compare_runs.py` against the committed `output/`.

The committed outputs and the equality checks are made for x86_64 Linux, the CI platform. On aarch64
one rerun cross-validation penalty differs beyond 1e-8 and `RERUN_CHECK` fails (see Limits).

## Limits

<!-- from results_notes.json, numbers filled from the outputs (update_readmes.py); do not edit by hand -->
<!--RESULTS-LIMITS-->
- **Our pathway scores are not the paper's.** On our scores 11 of the paper's 15 selected pathways have univariate p-values more than ten times larger than printed. pathifier gives the same scores with seeds 1, 2 and 3, and skipping the normalization, pathifier's filters or its stability option, linear expression (`experiments/pds_variants.txt`), a log2 scale (`experiments/pds_reference_scale.txt`), ComBat across the four data sets and three other probe-to-gene mappings (`experiments/pds_batch_mapping.txt`) do not bring them back. Every pathway and combined model result that differs follows from this.
- **A possible leak, not confirmed.** pathifier measures each sample's distance from a reference group and the paper names none. With the patients without relapse as the reference the scores carry the outcome: 11 of the paper's 15 pathways are then significant on Miller (6 with a random reference of the same size), refitted models keep 14 to 18 pathways, and Pawitan's and Ivshina's own models reach the printed AUCs. The paper's 15 pathways, its training p-value and its Desmedt results do not come back that way (`experiments/pds_nonrelapse_reference.txt`, `experiments/pds_pooled_reference.txt`). The pipeline gives pathifier no reference group.
- **The penalty is rounded to an integer**, because Table 2's clinical coefficients come back at exactly 8. For the other models this is our inference; at the unrounded penalty the genomic model keeps 5 pathways instead of 9 and its Miller AUC (0.733) falls below the clinical model's.
- **Desmedt.** Neither its pathways nor its genes carry enough relapse signal for cross-validation to keep any (`experiments/desmedt_penalty.txt`); the paper's Fig. 5 Desmedt results need a far smaller penalty.
- **Ivshina is not independent.** 232 of its 249 tumours are Miller's, with the same expression values gene for gene (GSE4922 re-deposits GSE3494's arrays; `output/datasets.json`), so its "test" results are mostly training results.
- **Miller's clinical data** are not in GEO. They come from Bioconductor's breastCancerUPP, with p53 from GSE4922; two patients without a relapse time count as time 0, which gives Fig. 1's p-values.
- **The expression values of Miller, Pawitan and Ivshina are natural logs** in GEO (mean ln 500), not log2. The pipeline uses them as downloaded; the Discussion's gene counts hold on the log2 scale (`experiments/coverage.txt`).
- **Clustering.** How the paper clustered the PAM50 genes (Fig. 1A) and the pathways (Fig. 3) is not given; no variant we tried gives its chi-square p-values (`experiments/`).
- **Fig. S1** uses 25 cross-validation runs per model, not 250 (72 models: 4 fractions, 18 draws each); 8 of them were rerun with 250 (`experiments/figS1_runs.txt`). Figs S1, S2 and S4 are compared as numbers, not as pictures.
- **Renders.** The committed `fig*_ours.png` and overlays are drawn with Pillow (no text is drawn); `compare_runs.py` compares them with a fresh run by decoded pixels, and the pixel scores to 1e-9.
- **Platform.** The committed outputs come from Linux; the checks of the default run (the rerun cross-validations and pathway scores equal to 1e-8, the outputs equal to the committed ones) are made for x86_64, the CI platform. On aarch64 one rerun cross-validation penalty (the first Fig. S1 model with 1/4 of the pathways) differs beyond 1e-8 and that check fails.
<!--/RESULTS-LIMITS-->
