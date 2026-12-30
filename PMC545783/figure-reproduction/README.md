# PMC545783 figure reproduction

The analyses of Wille et al. (2004) run again, and Tables 1 and 2, Figures 1 to 4 and 6 and the
claims of the text compared with the paper. The method is the package [`../package`](../package)
(`ggm3`); the pipeline calls it and holds no second copy.

## Results

<!-- results:start -->
| Item | Verdict | Measure | Why |
| --- | --- | --- | --- |
| Table 1, the genes and their AGI numbers | partly | 39 of 40 fields as printed | GGPPS7 (At3g14550) is in Table 1 and not in Additional data file 1, which has 39 genes. The other 39 names and AGI numbers agree. |
| Text: 118 arrays, 795 additional genes, 56 pathways | exact | 3 of 3 fields as printed |  |
| Fig. 1a | partly | 97.17% within 2.0 px (pass 99.0%, best control 95.8%) | The paper fitted the conventional model with MIM 3.1, a Windows program that is not open. Its text gives 178 of 780 edges; its Fig. 1a holds 903 points, the pairs of 43 genes, 178 of them at 1. Ours is our own backward selection under BIC on the 39 genes of the supplement: 183 of 741 edges (24.7%) against 178 of the 903 drawn (19.7%). The bootstrap seed is not given either. The program and the genes cannot be told apart as the cause. |
| Fig. 1b | partly | 2 of 10 fields as printed | The paper fitted the conventional model with MIM 3.1, a Windows program that is not open. Its text gives 178 of 780 edges; its Fig. 1a holds 903 points, the pairs of 43 genes, 178 of them at 1. Ours is our own backward selection under BIC on the 39 genes of the supplement: 183 of 741 edges (24.7%) against 178 of the 903 drawn (19.7%). The bootstrap seed is not given either. The program and the genes cannot be told apart as the cause. |
| Fig. 1c | partly | 73.86% within 24.0 px (pass 99.0%, best control 70.7%) | The paper fitted the conventional model with MIM 3.1, a Windows program that is not open. Its text gives 178 of 780 edges; its Fig. 1a holds 903 points, the pairs of 43 genes, 178 of them at 1. Ours is our own backward selection under BIC on the 39 genes of the supplement: 183 of 741 edges (24.7%) against 178 of the 903 drawn (19.7%). The bootstrap seed is not given either. The program and the genes cannot be told apart as the cause. |
| Fig. 2, edges at a bootstrap probability of 0.8 | partly | 24 of 31 fields as printed | The paper fitted the conventional model with MIM 3.1, a Windows program that is not open. Its text gives 178 of 780 edges; its Fig. 1a holds 903 points, the pairs of 43 genes, 178 of them at 1. Ours is our own backward selection under BIC on the 39 genes of the supplement: 183 of 741 edges (24.7%) against 178 of the 903 drawn (19.7%). The bootstrap seed is not given either. The program and the genes cannot be told apart as the cause. |
| Text: 178 edges in the conventional GGM, 31 at a bootstrap probability of 0.8 | differs | 0 of 4 fields as printed | The paper fitted the conventional model with MIM 3.1, a Windows program that is not open. Its text gives 178 of 780 edges; its Fig. 1a holds 903 points, the pairs of 43 genes, 178 of them at 1. Ours is our own backward selection under BIC on the 39 genes of the supplement: 183 of 741 edges (24.7%) against 178 of the 903 drawn (19.7%). The bootstrap seed is not given either. The program and the genes cannot be told apart as the cause. |
| Fig. 3a, edges of the MEP module | agrees | 22 of 22 fields as printed | Assumed: The edges are read from the vector drawing, between its boxes. |
| Fig. 3b, edges of the MVA module | agrees | 23 of 24 fields as printed; claims hold: c3 | The published panels show 903 gene pairs, the pairs of 43 genes. Additional data file 1 has 39 genes: GGPPS7 of Table 1 is not in it. Additional data file 4 labels 40 genes, our 39 and UPPS2, which is in neither Table 1 nor the data files; the other genes behind the 903 points are not named. Every one of our correlations lies on a published point. A further gene can only raise the largest p-value of a pair and adds factors to the product of Equation 5, so the published points include pairs and effects that our 39 genes cannot give. Leaving four of our own genes out moves the panels of Fig. 4 by as much as ours differ from the published ones. |
| Figs 3 and 4a, number of edges of the frequentist graph | differs | 0 of 2 fields as printed | The published panels show 903 gene pairs, the pairs of 43 genes. Additional data file 1 has 39 genes: GGPPS7 of Table 1 is not in it. Additional data file 4 labels 40 genes, our 39 and UPPS2, which is in neither Table 1 nor the data files; the other genes behind the 903 points are not named. Every one of our correlations lies on a published point. A further gene can only raise the largest p-value of a pair and adds factors to the product of Equation 5, so the published points include pairs and effects that our 39 genes cannot give. Leaving four of our own genes out moves the panels of Fig. 4 by as much as ours differ from the published ones. |
| Text: the two modules and their cross-talk candidates | agrees | 10 of 10 fields as printed | Assumed: The number of edges among the seven MVA genes is counted in Fig. 3b. |
| Fig. 4a | agrees | 99.78% within 2.0 px (pass 99.7%, best control 99.3%) | The published panels show 903 gene pairs, the pairs of 43 genes. Additional data file 1 has 39 genes: GGPPS7 of Table 1 is not in it. Additional data file 4 labels 40 genes, our 39 and UPPS2, which is in neither Table 1 nor the data files; the other genes behind the 903 points are not named. Every one of our correlations lies on a published point. A further gene can only raise the largest p-value of a pair and adds factors to the product of Equation 5, so the published points include pairs and effects that our 39 genes cannot give. Leaving four of our own genes out moves the panels of Fig. 4 by as much as ours differ from the published ones. |
| Fig. 4b | agrees | 94.47% within 2.0 px (pass 99.0%, best control 80.7%); claims hold: c1 | The published panels show 903 gene pairs, the pairs of 43 genes. Additional data file 1 has 39 genes: GGPPS7 of Table 1 is not in it. Additional data file 4 labels 40 genes, our 39 and UPPS2, which is in neither Table 1 nor the data files; the other genes behind the 903 points are not named. Every one of our correlations lies on a published point. A further gene can only raise the largest p-value of a pair and adds factors to the product of Equation 5, so the published points include pairs and effects that our 39 genes cannot give. Leaving four of our own genes out moves the panels of Fig. 4 by as much as ours differ from the published ones. |
| Fig. 4c | agrees | 99.34% within 2.0 px (pass 99.0%, best control 87.5%) | The published panels show 903 gene pairs, the pairs of 43 genes. Additional data file 1 has 39 genes: GGPPS7 of Table 1 is not in it. Additional data file 4 labels 40 genes, our 39 and UPPS2, which is in neither Table 1 nor the data files; the other genes behind the 903 points are not named. Every one of our correlations lies on a published point. A further gene can only raise the largest p-value of a pair and adds factors to the product of Equation 5, so the published points include pairs and effects that our 39 genes cannot give. Leaving four of our own genes out moves the panels of Fig. 4 by as much as ours differ from the published ones. |
| Text: theta decreases when the 795 genes are attached | exact | 2 of 2 fields as printed |  |
| Table 2, pathways that attach to the MVA pathway, the MEP pathway or both | partly | 11 of 17 fields as printed | The paper says that the portion of genes of each pathway was summed over the gene pairs and compared with 100 random sets. It does not say whether the portion is of the list or of the pathway, the level, or the pairs behind each column. Ours: the share of a pathway in each pair's list, summed over the pairs, above the 95% point of 100 random lists; the MEP and MVA columns use the pairs inside each pathway. All five pathways of the paper's MEP column come back; plastoquinone does not come back for MVA, and 4 pathways attach in a column of ours that the paper lists in none (Abscisicacidbiosynthesis, Asparaginemetabolism, GlycolysisGluconeogenesis, Purinemetabolism). |
| Text: the genes each of four pathways attaches to | partly | 1 of 4 fields as printed | The paper names the genes each of four pathways is 'predominantly linked' to and gives no rule. Ours ranks the isoprenoid genes by the number of the pathway's genes in the lists of their pairs and takes as many as the paper names. |
| Fig. 5, heat map of the hierarchical clustering | not attempted | not attempted | A heat map of 835 genes by 118 arrays in the order of a clustering whose linkage the paper does not give, with one isoprenoid gene more than the supplement holds. Any other linkage or gene set changes the order of the rows, so the picture cannot be laid over ours. The statement the paper draws from it is tested as its own item. |
| Text: hierarchical clustering shows no association of isoprenoid and downstream genes | partly | 1 of 2 fields as printed | The paper judged the heat map of Fig. 5 by eye and gives no linkage. Ours measures how far, in leaves of the dendrogram, each downstream gene is from the nearest isoprenoid gene of its side, against random genes. On the MVA side there is no association, as the paper says. On the MEP side the downstream genes are nearer than random genes with every linkage tried. |
| Fig. 6a, ROC curves, gamma = 2.5 | partly | 40.06% within 2.0 px (pass 99.0%, best control 35.6%) | The paper omits the details of its simulation. They are in the study it announces (Wille and Buhlmann 2006), whose Table 1 has the same mean numbers of edges. With that model the conventional model is last for every gamma, as published, and each area under a curve is within 0.02 of the published one; the order of the other three methods is not the published one. The curves are not the published areas, but averages over 100 random graphs do not fall within 2 px of the averages over another 100: our own curves from a second seed do not either. The seed, the largest degree and the weight range are not stated. |
| Fig. 6a, ROC curves, gamma = 1.5 | partly | 45.96% within 2.0 px (pass 99.0%, best control 28.9%) | The paper omits the details of its simulation. They are in the study it announces (Wille and Buhlmann 2006), whose Table 1 has the same mean numbers of edges. With that model the conventional model is last for every gamma, as published, and each area under a curve is within 0.02 of the published one; the order of the other three methods is not the published one. The curves are not the published areas, but averages over 100 random graphs do not fall within 2 px of the averages over another 100: our own curves from a second seed do not either. The seed, the largest degree and the weight range are not stated. |
| Fig. 6a, ROC curves, gamma = 0.5 | partly | 60.78% within 2.0 px (pass 99.0%, best control 48.9%) | The paper omits the details of its simulation. They are in the study it announces (Wille and Buhlmann 2006), whose Table 1 has the same mean numbers of edges. With that model the conventional model is last for every gamma, as published, and each area under a curve is within 0.02 of the published one; the order of the other three methods is not the published one. The curves are not the published areas, but averages over 100 random graphs do not fall within 2 px of the averages over another 100: our own curves from a second seed do not either. The seed, the largest degree and the weight range are not stated. |
| Fig. 6b, proportion of true edges, gamma = 2.5 | inconclusive | 13.05% within 2.0 px (pass 99.0%, best control 21.8%) | The paper omits the details of its simulation. They are in the study it announces (Wille and Buhlmann 2006), whose Table 1 has the same mean numbers of edges. With that model the conventional model is last for every gamma, as published, and each area under a curve is within 0.02 of the published one; the order of the other three methods is not the published one. The curves are not the published areas, but averages over 100 random graphs do not fall within 2 px of the averages over another 100: our own curves from a second seed do not either. The seed, the largest degree and the weight range are not stated. |
| Fig. 6b, proportion of true edges, gamma = 1.5 | partly | 15.47% within 2.0 px (pass 99.0%, best control 9.1%) | The paper omits the details of its simulation. They are in the study it announces (Wille and Buhlmann 2006), whose Table 1 has the same mean numbers of edges. With that model the conventional model is last for every gamma, as published, and each area under a curve is within 0.02 of the published one; the order of the other three methods is not the published one. The curves are not the published areas, but averages over 100 random graphs do not fall within 2 px of the averages over another 100: our own curves from a second seed do not either. The seed, the largest degree and the weight range are not stated. |
| Fig. 6b, proportion of true edges, gamma = 0.5 | partly | 36.24% within 2.0 px (pass 99.0%, best control 23.5%) | The paper omits the details of its simulation. They are in the study it announces (Wille and Buhlmann 2006), whose Table 1 has the same mean numbers of edges. With that model the conventional model is last for every gamma, as published, and each area under a curve is within 0.02 of the published one; the order of the other three methods is not the published one. The curves are not the published areas, but averages over 100 random graphs do not fall within 2 px of the averages over another 100: our own curves from a second seed do not either. The seed, the largest degree and the weight range are not stated. |
| Fig. 6a, area under each ROC curve | partly | 3 of 12 fields as printed, 7 more within noise | The paper omits the details of its simulation. They are in the study it announces (Wille and Buhlmann 2006), whose Table 1 has the same mean numbers of edges. With that model the conventional model is last for every gamma, as published, and each area under a curve is within 0.02 of the published one; the order of the other three methods is not the published one. The curves are not the published areas, but averages over 100 random graphs do not fall within 2 px of the averages over another 100: our own curves from a second seed do not either. The seed, the largest degree and the weight range are not stated. |
| Text: mean number of edges of the simulated graphs | partly | 0 of 3 fields as printed, 2 more within noise | The paper omits the details of its simulation. They are in the study it announces (Wille and Buhlmann 2006), whose Table 1 has the same mean numbers of edges. With that model the conventional model is last for every gamma, as published, and each area under a curve is within 0.02 of the published one; the order of the other three methods is not the published one. The curves are not the published areas, but averages over 100 random graphs do not fall within 2 px of the averages over another 100: our own curves from a second seed do not either. The seed, the largest degree and the weight range are not stated. |
| Text: 13 yeast genes attach to the galactose network | partly | 2 of 4 fields as printed | The paper says only that 13 genes attach significantly well. The reference of the ratios, the rule for significance and the starting network (theta before attaching, with all genes in the product as non-neighbours, as for Fig. 4b) were chosen here among the readings tried, because they give 13 genes. GCY1, MLF3 and YPL066W are among them. PCL10 and YEL057C are in one list each, one short of the rule. |
| Additional data file 4, picture of the correlation matrix | not attempted | not attempted | A picture of the correlation matrix of 40 genes (a corrgram), ordered by the first two principal components. One of its 40 genes, UPPS2, is in neither Table 1 nor the data files, so the picture cannot be redrawn as published. Its numbers are the correlations on the x axes of Figs 1 and 4, which are compared there: all of ours lie on a published point. The order of our 39 genes was not compared with the printed one. |
| Arithmetic check: the text's numbers from the paper's own table and figures | agrees | 3 of 3 numbers of the text come back from the paper's own table and figures: possible edges among the 40 genes of Table 1 780 (text 780); edges of the conventional GGM, counted in Fig. 1a 178 (text 178); edges at a bootstrap probability of 0.8, counted in Fig. 1c 31 (text 31). The panels of Figs 1 and 4 each hold 903 points, which is the number of pairs of 43 genes, not the 780 the caption gives; Fig. 2 draws 30 edges between its boxes. |  |
| Python package ggm3 and its tutorial | agrees | ggm3 0.1.0: wheel installed in a fresh environment and imported from it; tests 9 passed; tutorial 6 cells compared, 0 skipped (nondeterministic); TUTORIAL.md in sync |  |

2 exact, 8 agrees, 16 partly, 1 inconclusive, 2 differs, 2 not attempted; 19 open causes.

For a person:
- fig1.a: claims hold (c1) but the cause of the gap is open; a person decides
- fig1.c: claims hold (c1) but the cause of the gap is open; a person decides
- fig6.a.g25: claims hold (c6) but the cause of the gap is open; a person decides
- fig6.a.g15: claims hold (c6) but the cause of the gap is open; a person decides
- fig6.a.g05: claims hold (c6) but the cause of the gap is open; a person decides
- fig6.b.g25: claims hold (c6) but the cause of the gap is open; a person decides
- fig6.b.g15: claims hold (c6) but the cause of the gap is open; a person decides
- fig6.b.g05: claims hold (c6) but the cause of the gap is open; a person decides
- fig6.auc: claims hold (c6) but the cause of the gap is open; a person decides
<!-- results:end -->

The table and every verdict come from [`../results.json`](../results.json), computed by
`pipeline/check_results.py`. Each item there has its assumptions, the cause of a difference, the
hypotheses that were tested for it and the files that hold the evidence.

## What the code does, against the paper

| Paper | Here |
| --- | --- |
| 118 GeneChip arrays, 40 isoprenoid genes (Table 1), 795 genes of 56 other pathways (Additional data files 1 and 2) | The two files as published. File 1 has 39 of the 40 genes: GGPPS7 (At3g14550) is not in it. The vector panels of Figs 1 and 4 hold 903 points each, the pairs of 43 genes, so the figures were drawn from four more genes than the supplement has (`data.py`, `read_published.py`) |
| "Log-scaled gene-expression values" | Natural log of the raw values. Every one of our 741 correlations lies within 0.25 px of a published point's x position on the log scale, 74% on the raw scale (`compare.py`, `x_positions`) |
| Conventional GGM: backward selection under BIC with MIM 3.1 | MIM is a closed Windows program of another group. `ggm3.backward_selection` is our own: from the full model, remove the edge whose removal raises the deviance least while the deviance is below log n; any edge may go; each model is fitted by iterative proportional fitting. Restricted to decomposable models it is a sensitivity run (`analyze.py`) |
| Bootstrap of the conventional GGM (number of samples not stated) | 100 samples (the published probabilities are multiples of 0.01), rows drawn with replacement, seed 1 (`bootstrap.py`) |
| Frequentist approach: for each pair the largest p-value of ρ(i,j given k) = 0 over all k, adjusted "such as FDR", an edge below 0.05 | Likelihood ratio test (deviance −n log(1 − r²), 1 degree of freedom; the paper names the test and not its form), Benjamini and Hochberg over the 741 pairs, 0.05 (`ggm3.frequentist_graph`). Bonferroni, 903 tests and the pairwise test put into the maximum are sensitivity runs (`analyze.py`) |
| Latent random graph: Equation 5 iterated until θ changes by less than 1e-6 | The same, started at 0.5 (our choice; the paper gives no start); other starts change θ by less than 1e-6 (`ggm3.latent_graph`) |
| Attaching genes: θ of the 795 genes fixed "for example 1" | θ = 1. Before attaching, the 795 genes are in the product as non-neighbours. The paper does not say this; it was found by search and is what makes Fig. 4b come back (94% of the points against 65% for the 39 genes alone). The 107 pairs behind Table 2 depend on it (`analyze.py`, controls in `compare.py`) |
| Table 2: the portion of genes of each pathway, summed over the gene pairs, compared with 100 random sets; the kind of portion, the level and the pairs of each column are not stated | For each pair whose θ drops by more than 0.3, the genes that explain it; a pathway's share of each list, summed over the pairs, against the 95% point of 100 random lists (seed 7). Other statistics and seeds are sensitivity runs (`analyze.py`) |
| Fig. 5: hierarchical clustering of the 835 genes, "no association" | Not redrawn (the linkage and the order are not given). The claim is tested: the distance in the dendrogram from the downstream genes to the nearest isoprenoid gene against 1,000 random gene sets (`analyze.py`, `clustering`) |
| Simulation: scale-free graphs with 40 nodes, 100 observations, 100 graphs for each γ; "further details are of technical nature" | The model of the later study the paper announces (Wille and Bühlmann 2006, doi:10.2202/1544-6115.1170): degrees from a power law, edges joined at random, a latent variable for each edge with weights uniform on (−100, 100). Of the largest degrees tried, 10 gives mean numbers of edges nearest to the paper's. Seed 2004 (`simulate.py`) |
| The conventional GGM in the simulation: edges ranked "according to their sequential removal in the backward selection process" | The same, run on to the empty graph. Some simulated genes are nearly collinear and the fit by sweeps is too slow, so the search uses Newton steps and bounds from the Newton decrement (`newton=True`); it gives the same order of removal on the three graphs where both were run to the end, none of them of γ 2.5 (`output/searches.json`) |
| Galactose data of Ideker et al. 2001: 9 GAL genes, the genes that "attach significantly well" | The 20 experiments of Cytoscape's copy of the data. The nine deletion experiments without galactose are ratios against the wild type without galactose; its ratios are added to them, so that all 20 have one reference. A gene attaches when it is in more lists of the dropped pairs than chance gives: exact tail probability, Benjamini and Hochberg at 0.05. θ before attaching has all genes in the product as non-neighbours, as for Fig. 4b. The file as distributed, the comparison with 100 random lists (seed 11) and four other variants are sensitivity runs (`galactose.py`) |
| Figures | Each published panel is cut from the PDF at 300 dpi; its points, curves and edges are read from the PDF's vector drawing; ours are drawn on a copy of the panel and scored against the published marks (`read_published.py`, `compare.py`) |

## Layout

```text
figure-reproduction/
├── main.nf, nextflow.config, requirements.txt
├── results_notes.json        labels, assumptions, causes, claims and page text (written by hand)
├── pipeline/
│   ├── fetch_inputs.sh       the PDF, Additional data files 1 and 2 and the galactose data, SHA-256 checked
│   ├── read_published.py     the points, curves, bars and edges of the published figures, from the PDF
│   ├── frames.py             where each panel and its axes are on the PDF page
│   ├── data.py, networks.py  readers; the gene names, pathways and boxes of the figures
│   ├── bootstrap.py          the bootstrap of the conventional model
│   ├── analyze.py            the three models on the isoprenoid data, Table 2, the clustering test
│   ├── simulate.py           the simulation study (Figure 6)
│   ├── galactose.py          the galactose application
│   ├── compare.py            ours drawn on the published panels, the scores and their controls
│   ├── build_results.py      results_notes.json + the outputs -> results.json
│   ├── check_reproduction.py the check step
│   ├── build_page.py, page_template.html   the results page
│   ├── update_readmes.py     the results tables of the READMEs, from ../results.json
│   └── check_results.py, compare_runs.py, check_package.py   copied from Paper2Repro v0.9.1
├── published/                the 15 published panels (CC BY 2.0), with the licence note
└── output/                   the committed outputs of a full run
    ├── published_values.json what was read from the published figures
    ├── bootstrap.json        the 100 bootstrap models
    ├── analysis.json         every number of the isoprenoid analysis
    ├── simulation.json       the simulation (seed 2004); simulation_seed2.json, a second seed
    ├── galactose.json        the galactose application
    ├── comparison.json       the scores, controls and sensitivity runs of every panel
    ├── searches.json         one-off searches that the pipeline does not rerun
    └── figures/              figN_ours.png and figN_overlay.png for the 15 panels
```

## Run

From the repository root, in the repository's CI image
(`ghcr.io/jeonglab-bcm/fossil-ci@sha256:6a087f7cba05f4cb7b5e2a9f4ffe978ebb11e6dc9e9618ca0ce828eb4f1460fb`,
`ci/Dockerfile`), or with Python 3.12, uv, Java 21 and Nextflow 26.04.3:

```bash
pip install -r PMC545783/figure-reproduction/requirements.txt
nextflow run PMC545783/figure-reproduction/main.nf --outdir results
```

This downloads the inputs, reads the published figures, runs every analysis of the isoprenoid and
galactose data again, draws and scores the 15 panels, builds `results.json` and the page, checks
the package and compares everything with `output/`. The two long computations are rerun in part and
compared with the committed full runs: the first 3 of the 100 bootstrap models, and the first 2 of
the 100 simulated graphs of each γ (both seeds). About 5 minutes on 4 cores, downloads included, and 11 minutes on the CI runner. CI runs
the same command (`.github/workflows/reproduce-pmc545783.yml`) on every change to the paper's
folder. To recompute all 100 bootstrap models and all 600 simulated graphs (about 2.5 hours on 4 cores; the
workflow's `full` input):

```bash
nextflow run PMC545783/figure-reproduction/main.nf --outdir results --full
```

`--sources DIR` reuses a local copy of the downloads. `--python PATH` names the interpreter.

## Pipeline steps

1. `FETCH`: the PDF, the two expression files and the galactose data, SHA-256 checked.
2. `READ_PUBLISHED`: `read_published.py` reads the published points, bars, curves and edges from the PDF.
3. `BOOTSTRAP`: `bootstrap.py`; without `--full` the first 3 models are recomputed and compared with `output/bootstrap.json`.
4. `SIMULATE`, `SIMULATE_OTHER_SEED`: `simulate.py`; without `--full` the first 2 graphs of each γ are recomputed and compared.
5. `ANALYZE`: `analyze.py`, the three models, Table 2, the sensitivity runs.
6. `GALACTOSE`: `galactose.py`.
7. `COMPARE`: `compare.py` draws ours on the published panels and scores them, with the controls.
8. `PACKAGE`: `check_package.py` builds the package, installs it in a fresh environment, runs its tests and its tutorial.
9. `RESULTS`: `build_results.py`, then `check_results.py --write` computes every verdict.
10. `CHECK`: `check_results.py` passes, no verdict differs from the committed `../results.json`, and `compare_runs.py` finds the fresh outputs equal to `output/`.
11. `BUILD_PAGE`: the results page.

## Limits

- The authors' code was never released, and the conventional model was fitted with MIM 3.1, which is not open. Every number here comes from code written from the paper's text. Where the paper does not state a setting, our choice is in the table above and in `../results.json` with its sensitivity runs.
- The supplement has 39 of the 43 genes that the published figures were drawn from (903 points in each panel; the paper's text says 780 pairs). No panel of Figs 1, 3 or 4 can come back exactly. How much four genes move a panel is measured by leaving four of ours out (`comparison.json`, `four_genes_fewer`).
- The conventional model differs most: ours keeps 183 of 741 edges against the paper's 178 of 903, and 50 edges at a bootstrap probability of 0.8 against 31. Without MIM, the program and the four genes cannot be told apart as the cause.
- The simulation depends on random graphs with an unknown seed, largest degree and weight range. Two seeds of our own code do not lie within 2 px of each other either, but they are nearer to each other than ours is to the paper in all six panels, so the seed alone does not explain the gap. The areas under the curves are within 0.02 of the published ones.
- The galactose result depends on how the data file is read. As distributed (ratios against the wild type, 20 columns), none of the genes the paper names attaches; with the wild type as a column, three of five do.
- Fig. 5 is a heat map in the order of a clustering whose linkage the paper does not give. Additional data file 4 is a picture of the correlations of 40 genes, one of which (UPPS2) is in neither Table 1 nor the data files. Neither is redrawn.
- Wayback Machine: not searched. It answered HTTP 429 to every query from this session on 2026-12-30. Pages to look up: `http://www.hypergraph.dk` (MIM 3.1), the authors' group pages at ETH Zurich, and the supplement of Ideker et al. 2001.
- The committed outputs were computed on aarch64 (Linux). CI reruns them on x86-64; the check step compares numbers to a relative 1e-6 and prints the largest differences of the partial reruns.
