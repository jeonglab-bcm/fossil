# PMC4331676 figure reproduction

Xu et al. 2015 built SVM-PSSM-DT: a PSI-BLAST profile of each protein, turned into 2,000 numbers by
PSSM distance transformation, classified by an RBF support vector machine. This folder rebuilds
every step from the paper, reruns the paper's experiments on its own data, and compares each table,
figure and claim with the published one. The verdicts are in [`../results.json`](../results.json)
and in the [README one level up](../README.md#results); the results page is
<https://jeonglab-bcm.github.io/fossil/PMC4331676/>.

## Run

```bash
# From the repository root. Starts from the committed PSSMs and reruns everything after them:
# grid searches, jackknife and cross validation, the independent test, weights, sensitivity
# variants, the rebuilt iDNA-Prot, figures, scores, the package check and results.json (about an
# hour of CPU; the jackknife of iDNA-Prot's random forest is most of it).
# This is what CI runs.
nextflow run PMC4331676/figure-reproduction/main.nf --outdir results

# On the Skyriver cluster (every process a Slurm job, never on the login node):
sbatch PMC4331676/figure-reproduction/run_skyriver.sbatch

# Everything, the PSSMs included: PSI-BLAST for 1,261 chains against UniRef100 2014_01
# (about 200 CPU hours). Build the database first, as below.
sbatch PMC4331676/figure-reproduction/run_skyriver.sbatch --blastdb /path/to/uniref100 --blast /path/to/ncbi-blast-2.16.0+/bin
```

The database: download `uniref2014_01.tar.gz` (22 GB, sha256 in `results.json`) from
<https://ftp.uniprot.org/pub/databases/uniprot/previous_releases/release-2014_01/uniref/>, unpack
`uniref100.tar`, convert `uniref100.xml.gz` to FASTA (one record per cluster, the representative
sequence) and run `makeblastdb -dbtype prot` on it (33,613,081 sequences). The same for UniRef90
(20,200,107) gives the profiles of the sensitivity variant. BLAST+ 2.16.0 is the NCBI build
`ncbi-blast-2.16.0+-x64-linux.tar.gz`.

Python 3.12 with `requirements.txt` and the package (`pip install -r requirements.txt ../package`);
Nextflow 25.04.6 with Java 21; `uv` for the package check.

## Pipeline steps

| Process | Does |
| --- | --- |
| `FETCH` | `fetch_inputs.sh`: the supplement (benchmark), PDB186 and the six predictors' outputs (Lou et al. 2014), the published figures and 1AKH, each checked against its SHA-256. |
| `PREPARE` | `parse_datasets.py` (1,075 benchmark chains from the supplement PDF, 186 PDB186 chains, every defect of the supplement), `read_published.py` (Fig. 1 values, figure frames, the bar of Fig. 2C), `lou_comparators.py` (Table 4 rows and Fig. 5 curves of the earlier predictors), `akh_occurrences.py` (Fig. 2C), `paper_arithmetic.py` (statements recomputed from the paper's own tables; each one that does not come back names the item of `results.json` that must record it). |
| `PSIBLAST`, `PACK` | Only with `--blastdb`: `run_psiblast.sh` (3 iterations, E-value 0.001) and `pack_pssms.py`. Otherwise `output/pssm/pssm_uniref100_2014_01.npz` is used. |
| `HOMOLOGY` | `homology_filter.py`: benchmark chains above 25% identity to a same-class PDB186 chain (from blastp, rerun with `--blast`). |
| `BENCHMARK` | `experiments.py benchmark`: grid search and jackknife for PSSM-DT, its two halves and the four comparator encodings (Tables 1 to 3, Figs 3 and 4). |
| `LG_SWEEP` | `experiments.py lg`: 5-fold cross validation for LG = 1 to 14 on five splits (Fig. 1). |
| `INDEPENDENT` | `experiments.py independent`: PSSM-DT trained on the filtered benchmark, tested on PDB186 (Table 4, Fig. 5). |
| `IDNA_PROT` | `idna_prot.py`: iDNA-Prot rebuilt from Lin et al. 2011 (grey-model features, random forest), its jackknife on the benchmark and its test on PDB186 with and without the homology filter (Tables 3 and 4, Figs 4 and 5). |
| `WEIGHTS` | `experiments.py weights`: discriminant weights (Eq. 12) of the model trained on the whole benchmark (Fig. 2A, 2B). |
| `DEFINITION` | `bioseq_definition.py`: the package's PSSM-DT against the transliterated loops of BioSeq-Analysis2.0. |
| `SENSITIVITY` | `sensitivity.py`: the settings the paper does not state, one at a time (hypothesis tests for the causes): the database, the logistic PSSM, scaling, a wider grid, the comparators without tuning, the homology filter, and C and gamma chosen on PDB186 itself. Also the readings the cited papers give: PSSM-DDT and PSSM-SDT under each variant of PSSM-DT (`table1_halves`), the discriminant weights as refs 50 and Lingner and Meinicke 2008 compute them (`fig2_references`), PSSM-DT on occurrence probabilities instead of scores (`occurrence_probabilities`), and the DNAbinder encodings as Kumar et al. 2007 define them with ACC at other LG (`comparators_as_cited`). |
| `FIGURES` | `figures.py`: our curves, bars and heatmap drawn on the published pixel grids, overlays and two-way scores with controls. |
| `PACKAGE` | `check_package.py ../package`: wheel, fresh install, tests, tutorial rerun. |
| `RESULTS` | `build_results.py` (numbers plus `results_notes.json` into `results.json`: the noise band of Fig. 1 from its five splits, each figure's layout, the data-unit reading of curves that pixels cannot place, the result of each of the paper's conclusions; verdicts by `check_results.py`), `check_reproduction.py` (fails on a broken rule or any difference from `output/`), `build_page.py` (the results page), `pr_body.py` (the pull-request description). `build_results.py` also tests that every statement `paper_arithmetic.py` could not recompute is recorded on its item; that test is the item "The paper's own arithmetic". |

## What the code does against the paper

| Paper | Ours |
| --- | --- |
| PSI-BLAST against NCBI nr, 3 iterations, E-value 0.001 (nr of about 2014). | BLAST+ 2.16.0 `psiblast -num_iterations 3 -evalue 0.001` against UniRef100 release 2014_01 (33.6 million clusters, January 2014), the closest archived non-redundant set. UniRef90 2014_01 as a variant. The 2014 nr is not archived. |
| PSSM: L x 20 scores (Eq. 2); called "occurrence probabilities" but described as integer log-odds. | The raw integer log-odds scores of the ASCII PSSM, as BioSeq-Analysis2.0 uses them. The logistic transform is a variant. |
| PSSM-SDT and PSSM-DDT (Eqs. 3, 4), 400 x LG features. | `pssmdt.pssm_dt`; Eq. 3's indices are swapped against Eq. 2, we follow Eq. 4 and BioSeq-Analysis2.0 (identical to our transliteration of BioSeq-Analysis2.0's loops on 127 profiles; the toolkit itself was not run). |
| Sequences with no profile: not mentioned. | The 7 DNA strands among the positives get no PSI-BLAST hits; they are encoded from BLOSUM62 rows, as BioSeq-Analysis2.0 does. |
| LIBSVM, RBF; C and gamma by grid search with 5-fold cross validation; range not given. | scikit-learn `SVC` (LIBSVM) on features scaled to [-1, 1]; LIBSVM's default grid (log2 C -5..15, log2 gamma 3..-15); split seed 0; the pair is then fixed for the jackknife. Solver tolerance 1e-6, not LIBSVM's 1e-3: with 1e-3 the solver stops early enough that last-bit differences between CPUs (our cluster, GitHub's runners) moved decision values in the 4th digit and failed the rerun check; no printed value or verdict changed. |
| Jackknife (Tables 1 to 3), 5-fold cross validation (Fig. 1). | Leave-one-out on the precomputed kernel; stratified 5-fold, five splits per LG. |
| AvePscore-20, AvePscore-400, Pscore-100 [Lou 2014], ACC [Dong 2009], "in-house implementations". | As Lou et al. define them on the logistic PSSM (percentiles 0, 25, 50, 75, 100); ACC as auto-cross covariance of the logistic PSSM with LG = 5. Each gets its own grid search. |
| DNA-Prot and iDNA-Prot rebuilt in house (Table 3, Figs 4, 5). | iDNA-Prot rebuilt from Lin et al. 2011: 20 amino-acid frequencies and three grey-model GM(2,1) coefficients, a random forest of 560 trees with 5 features per split. DNA-Prot not rebuilt: its paper is behind a paywall and its archived package computes the features in a compiled 32-bit program that was not run (`output/one_off_checks.json`). |
| PDB186: benchmark chains with more than 25% identity to PDB186 removed with CD-HIT. | cd-hit cannot go below 40% (cd-hit 4.8.1 stops at 0.25 with "invalid clstr", `output/one_off_checks.json`); blastp alignments with cd-hit-2d's identity (identical residues over the shorter chain), same class only: 120 chains removed. Thresholds up to 99% and no filter as variants. |
| Comparator rows of Table 4 from Lou et al. | Recomputed from Lou et al.'s Information S1. |
| Discriminant weights W = A M (Eq. 12); a pair's weight is the "quadratic sum" of its positive descriptor weights. | `dual_coef_` times the scaled features of the support vectors; the root of the sum of squares over lg. Unscaled features, the other sign, plain class-mean differences, unit-length rows, absolute weights, a linear kernel and features built on occurrence probabilities as variants. |
| Fig. 2C: occurrences of the top four pairs on 1AKH chain A, in and out of the DNA-binding region (not defined). | Pairs at lag 1 to 5 on the chain's sequence; a residue is DNA-binding when a heavy atom lies within 4.5 Å of the DNA in 1AKH. |

## Figures and scores

Each figure is the PMC JPEG, 600 px wide. Our version is drawn on the same pixel grid: the axes are
fitted to the tick marks (`figures.py`, `GRID`, `F2A`, `F2B`), the published curves are picked out
by colour, and each curve is scored both ways at 2 px. Controls: another method's curve from our run
(wrong input), and near misses of our own curve: moved by 1 point of true positive rate up or down,
by 1 point of false positive rate left or right, scaled by 1.05 or 0.95, and moved by 3 points up
or down. The pass mark of a curve is 75% or 5 points above its best control, whichever is higher.
The 75% comes from the three curves of Fig. 5 drawn from Lou et al.'s published outputs, which are
the same data as the paper's and score 78 to 97%; dashed and dotted lines lose pixels in their gaps.

When a near miss scores higher than our curve, the pixel score cannot place the curve: moving ours
towards the published one helps, which says they differ but not by how much. `build_results.py`
then compares in data units. `figures.py` reads the published true positive rate off the figure at
false positive rates of 5 to 50% (the median of the curve's pixels in a column 1.2 points wide,
`scores.json`, `tpr_gap`), and each rate is a field that matches within 1 point, the size of the
near miss. The same curve then reads the same in Fig. 3 and Fig. 4. The reading is good to about a
point on the smooth curves of Figs 3 and 4 (the PSSM-DT curve, drawn in both, reads within 0.9
points) and is not used on the staircase curves of Fig. 5.

In our renders each curve has the line style of the published one and its own colour; in the
overlays each of our curves has its own tint, named in a key. Fig. 1 and Fig. 2 are compared as
values; their renders are for the eye, and the Fig. 1 overlay names our two colours in a key. In
Fig. 2 our weights are in arbitrary units, scaled so that our largest pair weight (71.13) is the
colour bar's 150 and our tallest bar (17.47) is the tallest published bar (57.6, read off the
figure). Both constants are assumptions of `fig2.a` and `fig2.b` in `results.json`, and the render
and the overlay say so in panel B. 17 of the 20 weights of panel B are negative in our model and
fall below the published axis (0 to 80); each is marked by a hollow triangle on the baseline. In
panel C our five occurrences on 1AKH chain A are boxes on the published sequence track, from the
first to the second residue of each pair: filled when a residue of the pair is within 4.5 Å of the
DNA, hollow when not (the render), green outlines over the published boxes (the overlay). Panel D
is the published one, greyed out and labelled "published, not redrawn". The overlay of panel A
shows the published heat map in red and ours in green and blue, so a cell present in only one of
them keeps its colour. In Figs 4 and 5 the published legend entry of DNA-Prot, which is not
rebuilt, is greyed out in our renders with a note above the legend.

## Layout

| Path | Content |
| --- | --- |
| `main.nf`, `nextflow.config`, `run_skyriver.sbatch` | The pipeline and the cluster profile. |
| `requirements.txt` | Pinned Python packages. |
| `results_notes.json` | What a person writes: labels, the paper's values, assumptions, causes, page prose. |
| `pipeline/` | The scripts above, plus `check_results.py` (the checker of the paper2repro skill, release 0.9.1, copied unchanged: it computes every verdict, asks for a layout record on each figure and lets a reviewer's `review` block set an item's verdict), `compare_runs.py` and `check_package.py` (from the paper2repro skill), `idna_prot.py`, `readme_tables.py`, `page_template.html`, `pr_body.py` (the pull-request description, written from `results.json`). |
| `published/` | The paper's figures (CC BY 4.0). |
| `output/pssm/` | The PSSMs of the 1,261 chains, packed (int8 scores), for UniRef100 and UniRef90 2014_01. |
| `output/run/` | Every number of the run (JSON). |
| `output/one_off_checks.json` | Checks made once by hand that the pipeline does not rerun: the real CD-HIT built from source, the web archive, the archived DNA-Prot package, the comparators with Lou et al.'s grid. |
| `output/figures/` | Renders, overlays and `scores.json`. |
| `output/sensitivity.json`, `homology_removed.tsv`, `blastp_bench_vs_pdb186.tsv`, `report.md`, `pr_body.md` | Variants, the filter, the check report and the pull-request description generated from `results.json`. |

## Limits

- The 2014 nr is gone, so no profile is the paper's. UniRef100 and UniRef90 of January 2014 move the
  PSSM-DT jackknife by half a point; how far the paper's nr would move it is unknown.
- The comparator encodings and the two rebuilt predictors are "in-house implementations" known only
  by citation. Ours follow the definitions of Lou et al. 2014 and, tuned, three of the four score
  1.3 to 4.4 ACC points above the paper's (ACC is 0.3 below); run at PSSM-DT's C and gamma they
  land within 2 points of the paper's. With the sums of Kumar et al. 2007 instead of Lou et al.'s
  means, the dimension-21 encoding comes within about a point of the paper's ACC, the
  dimension-400 one does not. How the paper defined and tuned them is not known, and the lead of
  PSSM-DT depends on it. Refs 70, 71 and 76 were read as abstracts only.
- The homology filter of the independent test cannot run as written and the paper does not say how
  many chains it removed; PDB186 does not come back with any filter we tried. Training without a
  filter reaches the paper's AUC only with UniRef90 profiles (87.46; UniRef100: 81.49), and
  neither run gives its SN, SP or curve.
- DNA-Prot is not rebuilt; a person with an x86 Linux machine can run its archived package
  (`output/one_off_checks.json`).
- PMC's figures are 600 px JPEGs; a 2 px tolerance is about half a percentage point on the ROC axes.
- Fig. 2D (a structure drawing) and Fig. 6 (a screenshot) are not results.
