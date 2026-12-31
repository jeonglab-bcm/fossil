# PMC1800866 figure reproduction

Passerini A, Andreini C, Menchetti S, Rosato A, Frasconi P. Predicting zinc binding at the proteome level.
*BMC Bioinformatics* 8:39 (2007). [doi:10.1186/1471-2105-8-39](https://doi.org/10.1186/1471-2105-8-39). CC BY 2.0.

The published figures in `published/` are the paper's (CC BY 2.0, attribution above). Nothing else of the paper,
its supplements or the authors' code is in this folder.

## Results

Every verdict is computed by `pipeline/check_results.py` from the numbers in `../results.json`; the results page
is generated from it. 39 results: 2 exact, 9 agree, 17 partly agree, 0 inconclusive, 6 differ, 5 not attempted.
Of the paper's sixteen conclusions listed in `results.json` (`claims`, each with a test our code computes), nine
hold on our run, five hold partly and two fail.

- **Main claim (exact, 9 of 9 printed comparisons).** The gated SPCH-SVM beats the local SVM in leave-one-out and
  in CV overall, and in leave-one-out on cysteines and on histidines alone (AURPC). The CV comparisons on C and on H,
  which the paper shows only in Figs 4b and 4c, are not fields of this item (a value the paper does not print is not
  a field); they are scored against the published curves in claim c2, and hold. In both tests a paired DeLong test on the same residues, C and H together, gives z = 5.71,
  p = 1.1e-8 (LOO) and z = 7.09, p = 1.3e-12 (CV).
- **LOO (partly).** AUC 0.893 ± 0.007 and 0.913 ± 0.007 (paper 0.895 ± 0.007, 0.914 ± 0.006); AURPC 0.678 and
  0.709 (paper 0.590 and 0.633).
- **CV (partly).** AUC 0.852 and 0.877 (paper 0.867, 0.890); AURPC 0.494 and 0.552 (paper 0.428, 0.500).
- **SPCHDE-SVM (partly).** D and E AUCs in LOO 0.74 ± 0.03 and 0.70 ± 0.06, as printed; in CV 0.70 and 0.63
  (paper 0.73, 0.65). For 'global performances were almost unchanged' (no numbers in the paper), our SPCHDE-SVM's
  AUC is within 0.01 of the SPCH-SVM's (0.904 and 0.873 against 0.913 and 0.877), but its AURPC over all four residue
  types is 0.06 and 0.07 lower (0.651 and 0.482 against 0.709 and 0.552); on C and H alone the two are within 0.006.
  D and E are better than random in both tests (AUC minus 2 SE above 0.5), so the paragraph's conclusion (claim
  c14: 'global performances were almost unchanged ... significantly better than random') holds partly.
- **Protein level (exact).** Zn4 chains are the easiest, as the text says, and SPCHDE scores above SPCH on Zn3
  chains in leave-one-out and in CV, as the text also says ('the only difference that can be noted by using [CHDE]
  instead of [CH] is an improvement in the performances for the Zn3 binding sites, as shown in Figures 5(c) and
  6(c)'). That it is the only difference (claim c12: the Zn3 gain larger than the change of every other
  protein-level curve) holds in leave-one-out but not in CV, where Zn1 (-0.052) and Zn4 (-0.031) change by more than
  Zn3 gains (+0.022), so c12 holds partly. These CV areas are noisy: drawing the chains with replacement (1,000
  draws, both models on the same draw) gives bootstrap SDs of 0.039 (Zn1, from 0.086 to 0.034 on about 20 chains),
  0.013 (Zn4) and 0.010 (Zn3), and neither change exceeds the Zn3 gain by more than twice their combined SD, so the
  CV 'no' is within the spread and does not show a larger change.
- **Tables 1 to 3 and Fig. 2 (partly).** 450 sites in 295 chains against 464 in 305. The 11 multiple-site-type
  counts of Table 1 come back exactly; the other counts are short, mostly in Zn4 (Zn3 is one over). The 9 chains Additional file 1
  does not list, with 1H79 (now iron), account for the 10 missing chains, but which of the 14 missing sites they hold
  cannot be tested, as they are not named. A wider ligand cutoff on today's coordinates (3.2 or 3.5 Å,
  `pipeline/cutoff_test.sh`) adds no site (450 at each) and breaks the multiple-site-type counts. The Table 2 sentences (histidines
  alike in Zn4 and Zn3, D and E more common in Zn3) hold on our sites. "Most structural sites consist of two
  semi-patterns whose distance ranges between 8 and 29" holds by two sites: 115 of our 227 Zn4 sites (50.7%) are
  SLS with 8 to 29 residues between the semi-patterns; 20 of our 135 SLS sites lie outside 8 to 29 (gaps up to
  204). The paper's own share with that limit cannot be recomputed, because Table 3 gives no separations (without
  the limit it is 141 of 239, 59%). Catalytic sites are mostly SL or LS (80 of our 124 Zn3 sites; the paper's
  Table 3, 79 of 123). 'Interface sites are observed as a single semi-pattern in each chain' (claim c10) is tested
  with the paper's own interface sites, Table 1's Zn2 ('2 (interface – Zn2)'): 25 of our 63 Zn2 sites have their two
  ligands as a single semi-pattern, and the paper's own Fig. 2a gives 25 of 65 (38%), so the sentence does not hold
  on the paper's data either and its failure does not set our run apart (as another reading, 5 of our 27 zincs with
  a donor in another chain are a single semi-pattern in each chain). The
  Fig. 2 semi-pattern covers 73% of our sites and 86% of our chains (95% and 96% in Zn4).
- **Fig. 1 (agrees; (b) partly by the numbers, agrees as reviewed).** 95% and 87% of our curves lie within 2 px of the published ones (100%
  and 99% the other way), against the repository's 90% pass mark; the best controls reach 62% and 47%. In (a) the
  C-only and H-only residue sets, whose curves lie inside the axes, score 0% and 2%; in (b) the H-only curve lies
  mostly outside the axes (748 of 1,000 points), so its 5% tests little, and C only scores 0%. Fig. 1 exists only as a 600 × 287
  raster at 87 ppi, so its 2 px tolerance is about 7 times looser than 2 px at 600 dpi, and (a) agrees only at
  that tolerance: at 1 px it scores 66%, below the 90% mark (at 3 px 98%). Our (b) runs about 1% low
  between separations 10 and 100 (scaled by 1.01 it scores 97%); where that comes from is open. The paper does not
  define the residues, the separation or the conditional; ours were found by scoring alternatives (see Details), so
  the verdicts rest on that choice. The text's description of the curves (claim c13: the highest peak below a
  separation of 3, a small one near 20, a residual correlation above zero) holds on ours (peaks at 2 and 19,
  correlation 0.163 at 1,000) and on the published curves traced from the raster. The review of #42 sets (b) from
  partly to agrees, so the figure agrees.
- **Figs 3 to 6 (partly; Fig. 4 agrees as reviewed).** The published curves are vector drawings, read out of the PDF as numbers, so each panel
  is compared as values: for every series, the interpolated precision at recall 0.1 to 0.9 and the area under the
  curve, ours against the published series of the same name, within 0.02 (twice the largest tick-label residual of
  the axis calibration). 2 to 23 of 10 to 40 values per panel come within it (Fig. 3a 2 of 20, Fig. 4c 9 of 20,
  Fig. 6b 23 of 40, where the Zn2 and Zn1 curves lie near zero), so every panel is 'partly' by the values rule,
  which counts fields and has no rule for controls; the curves themselves do not come back. The same count for the
  wrong inputs (the other test's curves in place of ours; random scores) shows how little it tells: on Fig. 3b and
  Fig. 6c a wrong input matches as many values as ours (4 and 6), and on Fig. 5b nearly as many (20 against 21). Drawn on the paper's own PDF frame (a layout record for every panel),
  each series of ours is scored against its own published series; the worst series has 5% to 28% of its pixels
  within 2 px (pooled over the series, as scored before, 8% to 39%), and on every panel that is no better than a
  near-miss control (the pixel rule gives inconclusive), on Fig. 4a no better than a wrong input (0.0468 against the
  Fig. 3a curves' 0.0474: differs). So the 'partly' on Figs 3 to 6 cannot be told apart from a wrong input or a
  near-miss variant; a person decides. On the CV panels the training variants, each
  also with Platt constants refitted to its own CV margins (11 runs), match at most 7 to 29 values (class weights
  with the 0-1 information column most often) and reach pixel scores of at most 0.14 to 0.33; none brings a curve
  back. For 'consistently outperforms' (claim c2), the gated curve at or above the local one at every one of 99
  recall levels fails on the paper's own curves (1 level of Fig. 3c and 3 of Fig. 4c, by at most 0.003), so c2 asks
  that it be nowhere more than 0.02 below (the resolution of the curves read from the PDF), which the published
  curves pass. Ours is below at 10 levels of Fig. 3c, by up to 0.053, and at 1 level of Fig. 4b, by 0.015, so c2
  holds partly (Fig. 3c).
  The review of #42 sets Fig. 4's three panels from partly to agrees, judging the difference to be noise rather than
  performance, and keeps Fig. 3 at partly with the note that our curves run above the published ones: ours is the
  higher value at 18, 19 and 15 of the 20 value fields of (a), (b) and (c).
- **Human proteome (differs).** About 2,010 zinc proteins from a stratified sample of 300 (95% interval 1,812 to
  3,083, with an exact bound for the stratum where none of 100 is called), against 2,833: sampling error is not
  ruled out on the total. But ours calls only 81 of the 100 sampled proteins both methods called (95% CI 72% to
  88%), where the paper called all of them, and confirms 59% (53% to 65%) of the 3,207 previously identified
  proteins, where the paper confirms 70%: the test of claim c3 (at least the paper's own share) fails; the Fig. 7
  distribution across reliability levels is untested. The SPCHDE-SVM's estimate (2,055) is within 3% of the
  SPCH-SVM's, as the paper says.
- **Ubiquitin proteases and ADAM-TS (differs).** Only 2 of the 65 proteases get all four cysteines of a
  CX2CX(43-50)CX2C above 0.7 (21 with three of the four), against about 50, so claim c15 holds partly (its second
  part, that the family binds zinc there, holds through the later structure 2HD5). In ADAM-TS 13 of 25 motif chains
  get only the first two histidines above 0.7 and the third histidine averages 0.21 (paper 0.32), so 'the SVMs can
  predict only a part of the pattern' (c16) holds, though the first two are high in 15 of 25, not in all.
- **Figs 8 and 9 (differs).** The same four cysteines of NP_060357.1 rank highest but at lower probabilities (0.81,
  0.82, 0.48, 0.54 against 0.90, 0.98, 0.67, 0.82), so only two pass 0.7 and the protein is not called. In Fig. 9
  the last two are 0.98 and 0.95 against 0.99, the first two lower (0.54 and 0.81); that protein is called.
- **Later structures (agree).** PDB 5ZLQ (2018) binds zinc with the three cysteines of NP_060357.1 the paper
  predicted and the fourth it proposed (Cys65, at 0.67); 2HD5 shows the CX2CX43CX2C site predicted for the UBP
  family (Fig. 9).
- **Fig. 8's model, on the paper's own template (differs).** Built on PDB 1ZSO, which the paper names (BLOSUM62
  alignment, 28% identity over 155 residues). Modeller 6v2 needs a licence key and cannot run here, so the model
  keeps the template's backbone and CB at every aligned position and places each cysteine SG at the three
  canonical chi1 rotamers. Three of the four cysteines come together (Cys33, Cys36 and Cys67, within 7.5 A
  CB-CB, the threshold an ideal Cys4 site allows); Cys70 stays 11.29 A from Cys33 and 10.65 A from Cys36, and
  8.09 A at the closest rotamers, against 3.7 to 3.9 A SG-SG in 5ZLQ, where all four hold the zinc. Superposed
  on 5ZLQ the model is 0.40 to 1.12 A out at the first three cysteines and 6.56 A out at Cys70, and its backbone
  is 4.98 A out over residues 65 to 72 against 2.26 A elsewhere: the template is a zinc-free homologue with no
  cysteine at any of the four positions, so the loop that carries the last ligand is not held in place. Whether
  Modeller's loop refinement closes the gap is untested, so the cause stays open.
- **Not attempted.** Fig. 7 and the 350/100 counts need the per-protein reliability levels in the Supporting
  Information of Andreini et al. 2006, which this session could not retrieve: the publisher answered HTTP 403 to
  our scripted client, and why it refused was not established. Also the two
  homology-model renderings, and the authors' code (lost).

The paper's main claim holds: the gated predictor beats the local one in both tests, on cysteines and on
histidines (AURPC), and significantly overall (paired DeLong p = 1.1e-8 and 1.3e-12). 'Consistently outperforms'
(c2) holds partly: our Fig. 3c falls 0.053 below the local curve, more than the 0.02 the paper's own curves stay
within. With [CHDE] the Zn3 chains improve in both tests; in CV the Zn1 and Zn4 curves change by more than the
Zn3 gain, though within twice the bootstrap spread, so 'the only difference' (c12) holds partly. Our predictor
confirms 59% (95% CI 53% to 65%) of the 3,207 previously identified human zinc proteins, below the paper's 70%, so
the test we gave the abstract's 'good agreement with previous, highly manually curated, efforts' (claim c3: at least
the paper's own share) fails; the agreement the paper shows in Fig. 7, across reliability levels, is untested
because Fig. 7 was not attempted. The sentence that interface sites are a single semi-pattern in each chain (c10)
fails on our Zn2 sites and on the paper's own Fig. 2a. Fig. 9's protein is called but Fig. 8's is not (c4 partly),
and about 50 proteases with the full CX2CX(43-50)CX2C (c15) do not come back. The AURPCs, the CV AUCs, the proteome
count, the recall-precision curves of Figs 3 to 6 and the single probabilities do not come back. Their cause is
open: we tested refitted Platt constants in leave-one-out and in CV (the AURPCs and AUCs move by 0.001 at most);
class weights and two scales of the descriptor's information column on the CV only (each moves some CV numbers
toward the paper's and others away); and, on a subset of 40 chains, PSI-BLAST with 2 and 5 iterations and with
inclusion E-value 0.01 (they move the AURPCs and AUCs by as much as the gaps, but both the same way, so the two do
not come back together; Figs 8 and 9 do not rise). None closes the gaps where it was run, and the paper's 2005 nr
profiles cannot be rebuilt. The work stopped short of running the training variants in leave-one-out (about 30 CPU
hours each, `run_loo.sbatch`), so they are not counted as tested hypotheses of the leave-one-out causes; a person
should run them.

## What the code does against the paper

| Step | Paper | Here |
| --- | --- | --- |
| Zinc chains and labels | 305 chains of the June 2005 PDB, 3 Å cutoff | The 296 chains and every C, H, D, E residue of Additional file 1, mapped to today's SEQRES (`parse_structures.py`, `run_svm.py prepare`). 15 chains need an offset; 28 of 13,837 LOO residues are dropped. |
| Sites (Tables 1 to 3, Figs 1, 2) | Donors within 3 Å | Side-chain donors of C, H, D, E, N, Q within 3 Å of each zinc in today's mmCIF, asymmetric unit (`analyze_sites.py`). |
| Profiles | PSI-BLAST on the 2005 nr, settings not given | PSI-BLAST 2.17.0, 3 iterations, defaults, on UniRef100 release 2010_01, the oldest UniRef archive (`run_psiblast.sh`, `run_profiles.sbatch`). |
| Descriptor | 20 profile values, entropy, relative weight, out-of-chain flag (p = 23) | Weighted observed percentages / 100, information per position, relative weight, flag (`spsvm.descriptors`). |
| Local SVM | Gaussian on a linear window kernel, k = 5 | RBF SVM on the 11 × 23 window, γ 0.1, C 5 (`spsvm.SPSVM`). |
| Semi-pattern SVM | Eq. 1 with a Gaussian on top, k = 6, gaps 0 to 7 | Eq. 1 as an explicit feature map (tested equal), RBF γ 0.05, C 5. |
| Platt, gating | A, B tuned; Eq. 2 | A, B of Additional file 1; Eq. 2 (`spsvm.gate`). |
| LOO and CV | HSSP ≤ 5 subset; SCOP-superfamily folds | The sets and folds of Additional file 1 (`run_svm.py`, `run_loo.sbatch`). |
| AURPC, AUC SE | Not stated; Wilcoxon-Mann-Whitney SE | Average precision of the pooled predictions; Hanley-McNeil SE (`evaluate.py`). |
| Protein level | ≥ 3 residues above a threshold | A chain's third-highest probability; positives per site type, negatives all metal-free chains. |
| Proteome | All 27,960 Build 35.1 proteins | A stratified sample of 300, plus the 65 USP and 26 ADAM-TS proteins (`sample_proteome.py`, `scan_proteome.py`). |

## Details

**Tables 1 to 3 and Figs 1 and 2.** Additional file 1 lists 296 of the 305 zinc chains. Today's 1H79 models its
four-cysteine metal as iron (FE2), so 295 chains have a zinc site. Counting only side-chain donors of the six
residue types of Table 2 brings back all 11 multiple-site-type counts (and 11 of the 21 values of Table 1);
counting every N, O or S atom (`output/sites/donors_any/tables.json`) gives 452 sites, 29 ligands from other residue
types, 2 of the 21 values and 1 of the 11 counts. Fig. 1 matches when X and Y are the C and H of the
zinc chains, the separation is the number of residues between them, and P(X|Y) is taken over pairs. This was found
by search: one choice at a time was changed (residue set C and H, C, H, D and E, or all residues; separation as the
residues between or the index difference; for (a), P(X|Y) over pairs or P(X bound | some bound residue within d)),
and the neighbours score 62% and 43% (index difference), 19% (the other conditional) and 0% (other residue sets),
against 95% and 87%. In Fig. 2b a
chain counts as covered when any of its sites holds the semi-pattern; the published 13 covered Zn1 chains need
this, because no Zn1 site can hold it.

**Figs 3 to 6.** The published curves are vector drawings; `extract_published_curves.py` reads them out of the PDF,
and `evaluate.py` compares them with ours as values (interpolated precision at recall 0.1 to 0.9 and the area,
per series, within 0.02) and as pixels, series by series. The wrong inputs are scored both ways too.

**Overlays.** Each committed `*_overlay.png` has a key strip under the figure that names the colour of each series
of ours: in Figs 3 and 4 red is our local and blue our gated curve; in Figs 5b and 6b red, blue, green and magenta
are our Zn4, Zn3, Zn2 and Zn1 curves; in Figs 5c and 6c red is CH Zn3 and blue CHDE Zn3; in Figs 5a and 6a red is
all chains. The published figure is drawn in grey, its legend included. In Fig. 1 ours is red on the published
figure (curves and prior line); in Fig. 2 red marks our covered count and blue our total at each bar.
The printed AURPCs sit 0.031 to 0.035 below the area under the paper's own curves (LOO 0.624 and 0.666, CV
0.462 and 0.531). On our curves, average precision, the trapezoid and the drawn area differ by 0.002 or less on the C and H
panels (at most 0.007, CV histidines), and fold-averaging changes nothing. So the gap is not an estimator choice we could find.

**Proteome.** The SPCH-SVM trained on all CV chains calls 81 of the 100 sampled proteins that both methods called,
4 of 50 that only Andreini et al. called, 10 of 50 that only the paper's predictor called, and 0 of 100 others.
The stratum with no call holds 24,165 proteins; its exact one-sided 97.5% bound (3.6%) adds up to 875 proteins to
the upper end of the interval, which is why the interval of the total, [1,812, 3,083], includes 2,833. With Platt
constants refitted to our own CV margins (a sensitivity test, not agreement), the estimate rises to 2,223 (SE 94).

**Sensitivity tests** (`output/sensitivity/sensitivity.json`, `output/psiblast_subset/psiblast_subset.json`). Each
changes one choice the paper leaves open and reports how far our numbers move; none is used for a verdict.
- Ours: CV AURPC 0.494 and 0.552, AUC 0.852 and 0.877, D and E AUC 0.70 and 0.63; proteome 2,010, Fig. 8 0.81, 0.82, 0.48, 0.54 (not called). Paper: CV AURPC 0.428 and 0.500, AUC 0.867 and 0.890, D and E 0.73 and 0.65; proteome 2,833; Fig. 8 0.90, 0.98, 0.67, 0.82.
- Platt constants refitted to our CV margins: CV AURPC 0.494 and 0.551, AUC 0.852 and 0.878; proteome 2,223, Fig. 8 0.85, 0.86, 0.56, 0.62 (not called).
- Class weights inversely proportional to class size: CV AURPC 0.454 and 0.524, AUC 0.849 and 0.876, D and E AUC 0.75 and 0.69; proteome 2,586, Fig. 8 0.90, 0.92, 0.82, 0.88 (called).
- Information column divided by log2(20): CV AURPC 0.532 and 0.569, AUC 0.869 and 0.885, D and E AUC 0.70 and 0.66; proteome 1,934, Fig. 8 0.56, 0.65, 0.47, 0.59 (not called).
- Shannon entropy in place of the information column: CV AURPC 0.453 and 0.515, AUC 0.847 and 0.872, D and E AUC 0.72 and 0.63; proteome 2,120, Fig. 8 0.88, 0.87, 0.66, 0.71 (called).
- Class weights and the entropy: CV AURPC 0.425 and 0.499, AUC 0.845 and 0.871, D and E AUC 0.74 and 0.65; proteome 2,316, Fig. 8 0.93, 0.92, 0.80, 0.87 (called).
- Class weights and the 0-1 information column: CV AURPC 0.483 and 0.537, AUC 0.859 and 0.879, D and E AUC 0.75 and 0.72; proteome 2,768, Fig. 8 0.99, 0.99, 0.95, 0.97 (called).
- PSI-BLAST, on 40 CV chains (20 with zinc) and the two proteins of Figs 8 and 9; change of local and gated AURPC, local and gated AUC against our profiles on the same chains: 2 iterations +0.054, +0.035, +0.017, +0.010; 5 iterations -0.017, -0.021, -0.008, -0.004; inclusion E-value 0.01 -0.002, -0.010, -0.001, -0.001. Fig. 8 with 2 iterations, 5 iterations, E-value 0.01: 0.77, 0.79, 0.47, 0.54; 0.63, 0.65, 0.48, 0.55; 0.69, 0.70, 0.48, 0.54. Our own setting rerun gives the committed profile for 42 of 42 queries.

No choice brings back the residue-level numbers, the proteome and the single probabilities together. Class weights with the 0-1 information column come closest overall; that combination was found by search, so it is reported here and not adopted.

**Paper slip.** Table 2 prints fa = 69.3 for cysteine in Zn4 sites; 663 / 956 = 69.35%, which rounds to 69.4
(every other cell rounds to nearest).

## Layout

| Path | Content |
| --- | --- |
| `main.nf`, `nextflow.config` | The pipeline; `-profile skyriver` runs each process as a Slurm job. |
| `run_skyriver.sbatch` | Runs the pipeline on the Skyriver cluster. |
| `run_profiles.sbatch`, `run_loo.sbatch` | The two slow steps, on the cluster: PSI-BLAST profiles and the leave-one-out. |
| `requirements.txt` | Pinned Python packages (Python 3.12); the method is `../package`. |
| `results_notes.json` | Labels, sources, assumptions, causes and pass marks, written by hand; merged with the run into `../results.json`. |
| `results.json` | The repository's results check (`tools/check_results.py`), generated by `pipeline/make_results_check.py`. |
| `pipeline/` | The steps (below), `check_results.py`, `compare_runs.py` and `check_package.py` from Paper2Repro, `params/` (checksums, the paper's printed tables). |
| `published/` | The paper's figures for comparison. |
| `output/` | The committed run: `struct/` (parsed PDB chains), `profiles/` (PSI-BLAST profiles, `.npz`), `predictions/` (candidates, CV and LOO predictions), `sites/`, `figures12/`, `evaluation/`, `proteome/`, `sensitivity/` (the training variants), `psiblast_subset/` (the PSI-BLAST subset test, run outside the pipeline), `cutoff_test/` (Table 1 at three ligand cutoffs, run outside the pipeline), `published_curves.json`, `package.json`. |

## Run

From the repository root, with Python 3.12, `pip install -r PMC1800866/figure-reproduction/requirements.txt ./PMC1800866/package`,
uv, Java 21 and Nextflow 25.04:

```sh
nextflow run PMC1800866/figure-reproduction/main.nf --outdir results          # about 17 min on 4 cores
nextflow run PMC1800866/figure-reproduction/main.nf --outdir results --full   # also refetch and parse the 2,314 PDB entries
sbatch PMC1800866/figure-reproduction/run_skyriver.sbatch                     # the same on the cluster
```

The default run reads the committed profiles and LOO predictions and reruns everything else, the five-fold CV of
both models included; its check step fails if the fresh run differs from `output/`. CI
(`.github/workflows/reproduce-pmc1800866.yml`) runs it on every pull request that touches this folder.

The slow steps run on the cluster and their outputs are committed:

```sh
sbatch PMC1800866/figure-reproduction/run_profiles.sbatch   # PSI-BLAST: database, 2,458 + 392 profiles (about 60 CPU hours)
python PMC1800866/figure-reproduction/pipeline/run_svm.py prepare <S1 dir> PMC1800866/figure-reproduction/output/struct/chains.tsv \
       PMC1800866/figure-reproduction/output/profiles/pdb_profiles.npz PMC1800866/work/svm
sbatch PMC1800866/figure-reproduction/run_loo.sbatch        # 3,843 SVM fits (about 30 CPU hours)
python PMC1800866/figure-reproduction/pipeline/run_svm.py merge CH PMC1800866/work/svm   # and CHDE
```

Table 1's ligand cutoff was tested outside the pipeline (a few minutes; output committed in `output/cutoff_test/`):

```sh
bash PMC1800866/figure-reproduction/pipeline/cutoff_test.sh <S1 dir> work/cutoff PMC1800866/figure-reproduction/output/cutoff_test/table1_by_cutoff.json
```

The PSI-BLAST settings were varied on a subset only (one machine, about 4 CPU hours; output committed in
`output/psiblast_subset/`): 40 CV chains drawn with a fixed seed and the two proteins of Figs 8 and 9, rerun with
2, 3 and 5 iterations and with inclusion E-value 0.01, and predicted by the models trained on the committed profiles:

```sh
python PMC1800866/figure-reproduction/pipeline/psiblast_sensitivity.py select <svm dir> PMC1800866/figure-reproduction/output/struct/chains.tsv \
       PMC1800866/figure-reproduction/output/proteome/proteome_sample.fa 20 20 1800866 subset.fa
PSIBLAST=<blast+ 2.17.0>/bin/psiblast bash PMC1800866/figure-reproduction/pipeline/psiblast_sensitivity.sh subset.fa PMC1800866/work/db/uniref100_2010_01 psb 4
python PMC1800866/figure-reproduction/pipeline/psiblast_sensitivity.py evaluate <svm dir> PMC1800866/figure-reproduction/output/profiles/human_profiles.npz \
       PMC1800866/figure-reproduction/output/psiblast_subset/psiblast_subset.json iter2=psb/iter2 iter3=psb/iter3 iter5=psb/iter5 e0.01=psb/e0.01
```

## Pipeline steps

| Process | Script | Does |
| --- | --- | --- |
| FETCH | `fetch_inputs.sh` | PDF, Additional files 1 and 3 and the figures from PMC's open-access bucket (Europe PMC as fallback), SHA-256 checked; PDB 5ZLQ, 2HD5 and 1ZSO; with `--full` the 2,314 PDB entries and the human proteome. |
| PUBLISHED | `published.py`, `extract_published_curves.py` | The published figures; the curves of Figs 3 to 6 as numbers from the PDF. |
| STRUCTURES | `parse_structures.py` (`--full`) | SEQRES and zinc contacts of the supplement's chains; otherwise the committed `output/struct`. |
| SITES | `analyze_sites.py`, `text_arithmetic.py` | Tables 1 to 3, Figs 1 and 2 counts (again with every N, O, S atom as a donor, `sites/donors_any/`); the text's claims, the significance statements included, from the paper's own tables, printed numbers and published curves. |
| FIGURES_1_2 | `figure1.py`, `figure2.py` | Renders, overlays and scores with controls. |
| PREPARE, CV | `run_svm.py` | Candidates on today's SEQRES; five-fold CV of the SPCH- and SPCHDE-SVM. |
| EVALUATE | `evaluate.py` | AURPC, AUC, protein-level curves, the text's comparisons, Figs 3 to 6 renders, overlays, value fields and series-by-series pixel scores. |
| PROTEOME | `scan_proteome.py` | The sample scan, Figs 8 and 9 probabilities, the families, the later structures, the Platt-refit sensitivity. |
| SENSITIVITY_CV, SENSITIVITY | `sensitivity.py` | The five-fold CV of both models and the proteome examples again under each training choice the paper leaves open (class weights, the information column's scale, the Shannon entropy, two combinations), each also with Platt constants refitted to its own CV margins; the committed LOO scored with the refitted constants. Hypothesis tests for the causes, never agreement. |
| MODEL | `model_fig8.py` | Fig. 8's homology model on the paper's template 1ZSO: the alignment, the model (`model/model_fig8.pdb`), the cysteine geometry with 5ZLQ as a positive control, and the hypothesis tests behind its cause. |
| PACKAGE | `check_package.py` | The package built, installed fresh, tested, its tutorial rerun. |
| RESULTS | `build_results.py`, `check_reproduction.py`, `build_page.py` | `results.json` with computed verdicts; the comparison with `output/` (`compare_runs.py`); the results page. |

## Limits

- The 2005 nr is not archived, and the paper gives no PSI-BLAST settings. Our profiles (UniRef100 2010_01) differ
  from the paper's, and the SVM and Platt parameters were tuned on the paper's profiles.
- Nine zinc chains of the paper are not in Additional file 1, and PDB entries changed after 2005 (1H79).
- The proteome count is a sample estimate; a full scan needs about 4,000 CPU hours of PSI-BLAST.
- Fig. 7 needs Andreini et al. 2006's per-protein reliability levels, from its Supporting Information on the
  publisher's site; the publisher answered HTTP 403 to this session's scripted client, and why, or whether the file
  is openly available, was not established. A person who can fetch it can rerun these items.
- The training variants (class weights, two descriptor scales) were run on the CV only. A leave-one-out run is about
  30 CPU hours per variant, and the work stopped short of it; a person should run them with `run_loo.sbatch`.
- Fig. 8's model is rebuilt on the paper's own template, but not with Modeller 6v2, which needs a licence key: the
  model carries no loop or side-chain refinement, so it cannot settle whether refinement would bring the fourth
  cysteine in. Fig. 9's model is not rebuilt at all, as the paper names no template; for both, later crystal
  structures test the claims instead. The renderings themselves are not reproduced.
