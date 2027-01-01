# PMC3730102 figure reproduction

Reproduction of the computed results of Lee et al. 2013, *Genome Research* 23:1283 (CoLP). The method is
the package [`../package`](../package) (`condloc`), implemented from this paper and from Lee et al. 2008
(NAR 36:e136), because the authors' server is gone and no code was released.

## Results

<!-- the table from ../results.json (check_results.py --markdown); do not edit by hand -->
<!--RESULTS-TABLE-->
7 agrees, 8 partly, 11 differs, 9 not attempted; 19 open causes.

| Item | Verdict | Measure | Why |
| --- | --- | --- | --- |
| Table 1A, static protein features | not attempted | not attempted | Lists the sources of the single-protein features; nothing to recompute. |
| Table 1B, gold-standard locations from GO | partly | 2 of 15 fields as printed | The GO release is not stated, and the six experimental codes the Methods name cannot give 4,570 proteins in any release up to 2008. The 4,570 proteins are those of Lee et al. 2008 (Table S3), which come back only from a 2007 release with all non-IEA codes. Mapping 2007 accessions onto current Swiss-Prot then loses about 330 proteins (merged and deleted entries). |
| Table 1C, pooled interaction network | differs | 0 of 2 fields as printed | BIND is gone (only its 1,500 links inside Ramani's set survive) and DIP needs a login; the release dates of the other sources are not stated. The rebuilt network is 4% larger in links and 4% smaller in proteins. |
| Table 1D, expression samples | agrees | 3 of 3 fields as printed | Assumed: GEO series and sample selection for the three conditions (GSE5281 and GSE5390 controls; GSE3185 and GSE9885 low-grade; GSE3185, GSE9885 and GSE4271 high-grade) |
| Fig. 1 | not attempted | not attempted | A diagram of the method. |
| Fig. 2A, location sharing by expression correlation | agrees | 4 of 4 fields as printed | Assumed: Gold standard from the GO release of 2007-01-01 with every evidence code except IEA |
| Fig. 2B, AUC of static and network features | partly | 2 of 5 fields as printed | Three of the four configurations round to within 0.01 of the paper (0.95, 0.92 and 0.87 against 0.95, 0.91 and 0.86), in the paper's order. Correlated pairs alone score 0.86 against 0.79: how many correlated pairs the paper took, and from which condition, is not stated; ours are as many as the physical links, from normal brain. Our curves rise faster at low false-positive rates than the published ones. |
| Fig. 2C, known links among the most correlated pairs | differs | 0 of 2 fields as printed | In normal brain the top 1,000 correlated pairs hold 21 times more known links than chance, as in the paper; in low- and high-grade glioma only 2 times. How the paper pooled several studies of different platforms into one ranking is not stated; our gliomas pool three series on five platforms, two of them small. |
| Fig. 2D, average AUC by kind of feature | differs | 0 of 6 fields as printed | The selected models (TR) reach 0.94 against 0.93. The five kinds of single sets are 0.02 to 0.04 higher than published (S 0.65, N1 0.69, N2 0.68, L1 0.67, L2 0.66 against 0.63, 0.66, 0.64, 0.64, 0.64); the gold standard (4,269 against 4,570 proteins) and the network are rebuilt. |
| Fig. 2E, selected feature sets | agrees | 2 of 2 fields as printed | Assumed: The GO feature set holds the terms of all three GO branches annotated without electronic evidence (IEA) in the 2007-01 file, the annotations the gold standard is drawn from; Proteins at equal distance: the first in accession order are taken, except in the GO set, where five gold-standard proteins with a single term (2 ER, 1 nucleus, 1 plasma membrane, 1 cytosol) go first; Gold standard from the GO release of 2007-01-01 with every evidence code except IEA |
| High-confidence locations (text) | differs | 0 of 4 fields as printed | 36,365 locations for 10,205 proteins at possibility 0.40 or more, 21% and 7% above the paper's 29,999 and 9,543. The calibration the paper describes comes back: at this cut 0.52% of gold-standard negatives are called (paper P < 0.005; under 0.5% in 11 of 13 locations in normal brain, 5.5% for nucleus and 1.7% for plasma membrane) and annotated proteins get 1.02 calls per annotated location and condition (paper 1.02). The excess is in proteins without a GO location: 23,998 locations for 6,708 proteins against 13,977 for 5,011. Our network holds 6,854 such proteins and 98% of them get a call; the paper's holds at most 6,287. The calibration figure (Suppl. Fig. S5) is in the unavailable supplement. |
| Fig. 3A, NKX2-2 location map | differs | 0 of 3 fields as printed | The top location of each condition comes from the whole rebuilt chain (gold standard, network, feature sets, coherence weights). Read cell by cell, the eight published maps differ from ours by 0.06 on average, and the top location is the same in 9 of 24 cases. Eight of the 15 validated proteins carry no GO term outside electronic annotation in the 2007 file and three carry one, so their GO neighbours are ties. The authors' five tied GO neighbours are known from their 2008 predictions and used here; the order behind the ties of the other 28 sets is not, and the network is rebuilt. 470 of our network proteins without a GO location share one whole map. In normal brain, nucleus is the top location of 52% of them and ER of 19% (Lee et al. 2008's predictions: 42% and 15%). |
| Fig. 3E, CPB1 location map | partly | 1 of 3 fields as printed | The top location of each condition comes from the whole rebuilt chain (gold standard, network, feature sets, coherence weights). Read cell by cell, the eight published maps differ from ours by 0.06 on average, and the top location is the same in 9 of 24 cases. Eight of the 15 validated proteins carry no GO term outside electronic annotation in the 2007 file and three carry one, so their GO neighbours are ties. The authors' five tied GO neighbours are known from their 2008 predictions and used here; the order behind the ties of the other 28 sets is not, and the network is rebuilt. 470 of our network proteins without a GO location share one whole map. In normal brain, nucleus is the top location of 52% of them and ER of 19% (Lee et al. 2008's predictions: 42% and 15%). |
| Fig. 4A, KIF13A location map | differs | 0 of 3 fields as printed | The top location of each condition comes from the whole rebuilt chain (gold standard, network, feature sets, coherence weights). Read cell by cell, the eight published maps differ from ours by 0.06 on average, and the top location is the same in 9 of 24 cases. Eight of the 15 validated proteins carry no GO term outside electronic annotation in the 2007 file and three carry one, so their GO neighbours are ties. The authors' five tied GO neighbours are known from their 2008 predictions and used here; the order behind the ties of the other 28 sets is not, and the network is rebuilt. 470 of our network proteins without a GO location share one whole map. In normal brain, nucleus is the top location of 52% of them and ER of 19% (Lee et al. 2008's predictions: 42% and 15%). |
| Fig. 5B, RNF138 location map | partly | 2 of 3 fields as printed | The top location of each condition comes from the whole rebuilt chain (gold standard, network, feature sets, coherence weights). Read cell by cell, the eight published maps differ from ours by 0.06 on average, and the top location is the same in 9 of 24 cases. Eight of the 15 validated proteins carry no GO term outside electronic annotation in the 2007 file and three carry one, so their GO neighbours are ties. The authors' five tied GO neighbours are known from their 2008 predictions and used here; the order behind the ties of the other 28 sets is not, and the network is rebuilt. 470 of our network proteins without a GO location share one whole map. In normal brain, nucleus is the top location of 52% of them and ER of 19% (Lee et al. 2008's predictions: 42% and 15%). |
| Fig. 5C, TLX3 location map | partly | 1 of 3 fields as printed | The top location of each condition comes from the whole rebuilt chain (gold standard, network, feature sets, coherence weights). Read cell by cell, the eight published maps differ from ours by 0.06 on average, and the top location is the same in 9 of 24 cases. Eight of the 15 validated proteins carry no GO term outside electronic annotation in the 2007 file and three carry one, so their GO neighbours are ties. The authors' five tied GO neighbours are known from their 2008 predictions and used here; the order behind the ties of the other 28 sets is not, and the network is rebuilt. 470 of our network proteins without a GO location share one whole map. In normal brain, nucleus is the top location of 52% of them and ER of 19% (Lee et al. 2008's predictions: 42% and 15%). |
| Fig. 6A, GFRA4 location map | partly | 1 of 3 fields as printed | The top location of each condition comes from the whole rebuilt chain (gold standard, network, feature sets, coherence weights). Read cell by cell, the eight published maps differ from ours by 0.06 on average, and the top location is the same in 9 of 24 cases. Eight of the 15 validated proteins carry no GO term outside electronic annotation in the 2007 file and three carry one, so their GO neighbours are ties. The authors' five tied GO neighbours are known from their 2008 predictions and used here; the order behind the ties of the other 28 sets is not, and the network is rebuilt. 470 of our network proteins without a GO location share one whole map. In normal brain, nucleus is the top location of 52% of them and ER of 19% (Lee et al. 2008's predictions: 42% and 15%). |
| Fig. 6B, PSPN location map | partly | 1 of 3 fields as printed | The top location of each condition comes from the whole rebuilt chain (gold standard, network, feature sets, coherence weights). Read cell by cell, the eight published maps differ from ours by 0.06 on average, and the top location is the same in 9 of 24 cases. Eight of the 15 validated proteins carry no GO term outside electronic annotation in the 2007 file and three carry one, so their GO neighbours are ties. The authors' five tied GO neighbours are known from their 2008 predictions and used here; the order behind the ties of the other 28 sets is not, and the network is rebuilt. 470 of our network proteins without a GO location share one whole map. In normal brain, nucleus is the top location of 52% of them and ER of 19% (Lee et al. 2008's predictions: 42% and 15%). |
| Fig. 6C, RET location map | agrees | 3 of 3 fields as printed | The top location of each condition comes from the whole rebuilt chain (gold standard, network, feature sets, coherence weights). Read cell by cell, the eight published maps differ from ours by 0.06 on average, and the top location is the same in 9 of 24 cases. Eight of the 15 validated proteins carry no GO term outside electronic annotation in the 2007 file and three carry one, so their GO neighbours are ties. The authors' five tied GO neighbours are known from their 2008 predictions and used here; the order behind the ties of the other 28 sets is not, and the network is rebuilt. 470 of our network proteins without a GO location share one whole map. In normal brain, nucleus is the top location of 52% of them and ER of 19% (Lee et al. 2008's predictions: 42% and 15%). |
| SMAD4 location map (text, Suppl. Fig. S6A) | agrees | 3 of 3 fields as printed | The top location of each condition comes from the whole rebuilt chain (gold standard, network, feature sets, coherence weights). Read cell by cell, the eight published maps differ from ours by 0.06 on average, and the top location is the same in 9 of 24 cases. Eight of the 15 validated proteins carry no GO term outside electronic annotation in the 2007 file and three carry one, so their GO neighbours are ties. The authors' five tied GO neighbours are known from their 2008 predictions and used here; the order behind the ties of the other 28 sets is not, and the network is rebuilt. 470 of our network proteins without a GO location share one whole map. In normal brain, nucleus is the top location of 52% of them and ER of 19% (Lee et al. 2008's predictions: 42% and 15%). |
| Figs 3B-D and 3F-H | not attempted | not attempted | Confocal imaging, Western blots, cell counts and the other wet-lab results cannot be regenerated; their observations are used only as labels. |
| Figs 4B-D | not attempted | not attempted | Confocal imaging, Western blots, cell counts and the other wet-lab results cannot be regenerated; their observations are used only as labels. |
| Figs 5D-I | not attempted | not attempted | Confocal imaging, Western blots, cell counts and the other wet-lab results cannot be regenerated; their observations are used only as labels. |
| Figs 6A-C images, 6D-G | not attempted | not attempted | Confocal imaging, Western blots, cell counts and the other wet-lab results cannot be regenerated; their observations are used only as labels. |
| Fig. 7 | not attempted | not attempted | Confocal imaging, Western blots, cell counts and the other wet-lab results cannot be regenerated; their observations are used only as labels. |
| Figs 3I and 3J, 100 location tests of 20 proteins | differs | 0 of 5 fields as printed | Our maps call 16 of the 28 observed locations (paper 20) and 9 of the 72 unobserved (paper 2): 79 of the 100 tests come back against 90. |
| Mislocated proteins (text) | differs | 0 of 1 fields as printed | Our rule gives 338 proteins against 157. Moves from the ER to the nucleus are the largest class, as in the paper (Fig. 5A), but none of the 15 validated mislocations is among the 338. The test behind 'P < 0.01' (Suppl. Fig. S15) is in the unavailable supplement. |
| Fig. 5A, kinds of mislocation | differs | 0 of 7 fields as printed | ER to nucleus is the largest class, as in the paper (46.2% against 21.66%), and ER to plasma membrane (6.5% against 6.37%) and cytosol to nucleus (2.7% against 3.18%) come back. The three published moves into the ER (nucleus, plasma membrane and cytosol to ER: 33.75% together) make up 3% of ours; plasma membrane to nucleus is 9.8% against 3.82%, and nucleus to plasma membrane, which the paper does not label, 12.7%. |
| Figs 4E-G, KIF13A neighbourhood | differs | 0 of 3 fields as printed | KIF13A has 6 links in our network and none to COG2; its AP1G1 link is less coherent in normal brain than in glioma, the reverse of the figure. |
| Blinded candidate test, 10 proteins (text) | partly | 4 of 10 fields as printed | Four of the five proteins predicted stable come back stable in the same location; none of the five predicted mislocations comes back. |
| 15 validated mislocations (text) | differs | 0 of 15 fields as printed | The top location of each condition comes from the whole rebuilt chain (gold standard, network, feature sets, coherence weights). Read cell by cell, the eight published maps differ from ours by 0.06 on average, and the top location is the same in 9 of 24 cases. Eight of the 15 validated proteins carry no GO term outside electronic annotation in the 2007 file and three carry one, so their GO neighbours are ties. The authors' five tied GO neighbours are known from their 2008 predictions and used here; the order behind the ties of the other 28 sets is not, and the network is rebuilt. 470 of our network proteins without a GO location share one whole map. In normal brain, nucleus is the top location of 52% of them and ER of 19% (Lee et al. 2008's predictions: 42% and 15%). |
| The paper's own numbers against each other | agrees | Table 1B counts sum to 5,252; the Fig. 3I cells read from the figure give Fig. 3J's 20, 8, 2 and 70 (90 of 100); each Fig. 5A share is a whole number of the 157 mislocations (34, 25, 19, 10, 9, 6, 5) |  |
| Random and permuted-expression controls (Suppl. Figs S12, S13, S35) | not attempted | not attempted | The supplementary figures with the numbers, and the permutation scheme, are in the Genome Research supplement, which could not be fetched; our maps do not reproduce the 15 validated mislocations to begin with. |
| Supplemental Tables S1 and S2 (all predictions, 157 mislocations) | not attempted | not attempted | The tables are on genome.cshlp.org only, behind a Cloudflare challenge; the CoLP server that also served them is gone. |
| Python package condloc and its tutorial | agrees | condloc 0.1.0: wheel installed in a fresh environment and imported from it; tests 9 passed; tutorial 6 cells compared, 0 skipped (nondeterministic); TUTORIAL.md in sync |  |
<!--/RESULTS-TABLE-->

The static part of the method comes back: interacting proteins that are co-expressed share a location most
often, and the selected models predict GO locations with an AUC of 0.94 in leave-two-out cross-validation
(paper 0.93). Four settings the paper does not state were recovered. The confidences the authors published in
2008 for 3,767 human proteins (Lee et al. 2008, Table S15) decode exactly into neighbour votes: they fix the
confidence formula, show that the GO feature set holds cellular-component terms and no electronic annotations,
and give the five neighbours a protein without GO terms is assigned (2 ER, 1 nucleus, 1 plasma membrane,
1 cytosol). The paper's counts imply that gold-standard proteins are scored with themselves for the maps. With
these the calibration the paper describes comes back (0.5% of gold-standard negatives called at possibility
0.40) and moves from the ER to the nucleus are the largest class of mislocation, as published. The maps
themselves do not: 36,365 high-confidence locations against 29,999, 338 mislocated proteins against 157, and
none of the 15 validated mislocations as published. Most validated proteins have no GO term in the 2007 data,
so their maps hang on tied neighbours in the other feature sets, on the network (BIND and DIP are not
available) and on the settings in the unavailable supplement (the calibration and the mislocation test).

## What the code does against the paper

| Step | Paper | Here |
| --- | --- | --- |
| Gold standard | GO cellular component via AmiGO, six experimental codes, 13 locations, 4,570 proteins (Table 1B). Release not stated. | The 4,570 proteins are Lee et al. 2008's (its Table S3 has the same count). The six codes give 1,248 to 1,512 proteins in every 2007 and early 2008 release; GO 2007-01-01 with every code but IEA gives 4,597 before mapping. Mapped onto current Swiss-Prot: 4,269. The search over 21 releases and five code sets is in [`search/gold_standard_search.json`](search/gold_standard_search.json) (a one-off record, not part of the pipeline). |
| Network | HPRD, BIND, Reactome, DIP, Rual, Stelzl, Ewing, Ramani: 80,970 links, 10,819 proteins. | HPRD and Reactome complexes (Pathway Commons 2011 archive), Rual, Stelzl and Ewing (BioGRID 2011, by PubMed ID), Ramani 2005 without orthology-only links. BIND is gone and DIP needs a login. 84,309 links, 10,351 proteins. |
| Expression | 82 normal, 23 low-grade, 134 high-grade samples from five cited studies; no accessions. | GSE5281 and GSE5390 controls; GSE3185 and GSE9885 low-grade tumours; GSE3185, GSE9885 (tumour channel) and GSE4271 high-grade. 82, 23 and 134. log2, kNN imputation under 30% missing, quantile normalisation, probe average. |
| Features | 29 sets: 9 single-protein, N and L up to distance 2 (Lee et al. 2008). | As in Lee et al. 2008: AA, dAA, gAA, cHPo, cHPi, cSCM (lags 1 to 40), pAA, InterPro, GO; N1, N2, L1, L2 with w = 1/(Psi + rho), rho = 2. InterPro from current UniProt. The GO set holds the terms of all three branches annotated without electronic evidence in the 2007-01 file. Lee et al. 2008 say cellular-component terms were left out, but without them the GO set alone scores a mean AUC of 0.73 against 0.85 read from Fig. 2E and 0.87 in their Table D3; with them 0.90. The confidences Lee et al. 2008 published for 3,767 human proteins (Table S15) agree: proteins with electronic annotations only get the GO votes of proteins with no term, proteins with cellular-component terms only do not (`search/feature_search.json`). |
| Classifier | DC-kNN, forward selection on AUC, leave-two-out cross-validation. | k = 5, Euclidean distance, mu_l = [(1/(kM)) sum n_ml phi_m]^(1/sqrt M) with the phi_m (single-set AUCs) scaled to sum to 1; leave-two-out as two random halves (one selects, the other reports, both ways). The division by M is not in the printed formula: all 3,774 confidences Lee et al. 2008 published for nucleus, plasma membrane, cytosol and ER (Table S15) are exact values of this form. It changes no figure, because AUCs and possibility degrees depend on the order of the confidences only. Proteins at equal distance are taken first in accession order; the paper gives no rule. In the GO set five one-term gold-standard proteins go first (2 ER, 1 nucleus, 1 plasma membrane, 1 cytosol): those are the votes the 2008 confidences show for proteins without a GO term, and no order of the 2007 annotation file gives them. 2,899 network proteins have no GO term, so this decides their GO votes (`search/feature_search.json` gives the decoding and the alternatives that were run). |
| Conditions | Coherence Phi = -log2 Psi[min(med)/MEDIAN r] weights the network features. | Psi is the upper-tail share of links; the weights multiply the path weights, scaled to a median of 1; studies averaged by sample count. |
| Possibility and calls | P_l(c) from the gold-standard distributions; high confidence at P >= 0.40, said to be P < 0.005. | The formula as printed, with every gold-standard protein scored with itself in the training set as its own nearest neighbour. The paper does not state this; its counts imply it (16,022 calls for 4,532 annotated proteins over three conditions against 5,252 annotated locations), and scoring them without themselves puts the median possibility at 0.43. High confidence at possibility 0.40 or more, the cut Fig. 3I's marked cells follow; it calls 0.5% of gold-standard negatives, the paper's P < 0.005. The count at confidence above 99.5% of the negatives is in `output/clm.json`. |
| Mislocation | P < 0.01 between normal brain and glioma (Suppl. Fig. S15). | The top location changes between normal brain and both gliomas, and the new one is high-confidence in both gliomas but not in normal brain. Three other versions are counted in `output/clm.json`. |

Fig. 3I's observed locations (+ and -) were read cell by cell from the figure; the reading gives the paper's
own Fig. 3J counts (20, 8, 2 and 70).

## Layout

| Path | Content |
| --- | --- |
| `main.nf`, `nextflow.config` | The pipeline. |
| `requirements.txt` | Pinned Python packages. |
| `results_notes.json` | Labels, the paper's values, sources, assumptions, causes and the page prose (written by hand). |
| `pipeline/fetch_inputs.sh` | Downloads every input and checks its SHA-256. |
| `pipeline/settings.py` | Every setting, with where it comes from. |
| `pipeline/prepare.py` | Gold standard, network and expression (Table 1). |
| `pipeline/train.py` | Feature sets, leave-two-out DC-kNN, Fig. 2. |
| `pipeline/conditional.py` | Location maps per condition, high-confidence calls, Fig. 3I/J, mislocations, Fig. 5A, the named proteins. |
| `pipeline/figures.py` | Renders the paper's vector figures at 600 dpi from PMC's PDF and crops the published panels; draws ours at the same size and positions, and overlays the two. Labels, axes, ticks and legend keys are the paper's own vector outlines where the PDF has them; everything that depends on data is drawn from our numbers; labels inside raster images (Fig. 6) and our numbers are set in Liberation Sans. Rows, columns and the grey dendrograms of Fig. 2E keep the paper's order. A Fig. 5A peak above the published axis (20%) leaves the panel at its top edge; its label gives the value. The overlay therefore shows where the data differ and is no independent test of layout. |
| `pipeline/build_results.py`, `check_results.py` | `../results.json` and its verdicts. |
| `pipeline/build_page.py`, `page_template.html` | The results page. |
| `pipeline/check_reproduction.py`, `compare_runs.py`, `check_package.py` | The check step. |
| `pipeline/update_readmes.py` | Writes the results tables of the READMEs. |
| `published/` | The published panels, cropped, with the licence note. |
| `output/` | What the pipeline writes: `prepare.json`, `fig2.json`, `model.json`, `clm.json`, `figures.json`, `fig*_ours.png`, `fig*_overlay.png`. |
| `search/` | The one-off searches: the gold standard's GO release, the GO feature set and the order of tied neighbours. |

## Run

From the repository root:

```bash
pip install -r PMC3730102/figure-reproduction/requirements.txt
```

```bash
nextflow run PMC3730102/figure-reproduction/main.nf --outdir results
```

About 15 minutes on 4 cores. `--sources DIR` reuses local copies of the inputs. CI runs the same command
(`.github/workflows/reproduce-pmc3730102.yml`) on every pull request that touches this paper.

## Pipeline steps

1. `FETCH`: download the inputs, check SHA-256.
2. `PREPARE`: Table 1B to 1D.
3. `TRAIN`: the 29 feature sets, leave-two-out, Figs 2A to 2E, the models chosen on the whole gold standard.
4. `CONDITIONAL`: coherence per condition, location maps, calls and mislocations.
5. `FIGURES`: our panels and overlays.
6. `PACKAGE`: `check_package.py` on `../package`.
7. `RESULTS`: `results.json`, verdicts by `check_results.py`.
8. `PAGE`: the results page and `report.md`.
9. `CHECK`: `check_results.py`, verdicts against the committed `../results.json`, and `compare_runs.py` against `output/`.

## Limits

- UniProt has no download pinned by release. The pipeline takes the current human Swiss-Prot entries, checks
  them against release 2026_04, and reports a new release as a warning; when one comes, the check step will
  flag any number that moves. InterPro motifs and gene mappings come from that release, not from 2012.
- The GO release, the evidence codes, the network sources' versions and the expression accessions are found,
  not given; each is an assumption in `../results.json`.
- How leave-two-out was run, the possibility calibration, the test for mislocations and the permutation scheme
  are in the supplement we could not fetch. Our choices are listed above and in `pipeline/settings.py`.
- The committed renders (`output/fig*.png`) and the results page come from the CI runner (`ubuntu-24.04`, x86_64). In the cloud container that built this reproduction, every number came out the same but matplotlib placed text glyphs a fraction of a pixel differently, so its PNGs differ from the runner's at glyph edges only.
- The wet-lab panels (Figs 3B to 3D, 3F to 3H, 4B to 4D, 5D to 5I, 6D to 6G and 7) cannot be regenerated.
