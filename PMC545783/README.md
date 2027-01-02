# PMC545783: Sparse graphical Gaussian modeling of the isoprenoid gene network in *Arabidopsis thaliana* (Wille et al. 2004)

Wille A, Zimmermann P, Vranová E, Fürholz A, Laule O, Bleuler S, Hennig L, Prelić A, von Rohr P,
Thiele L, Zitzler E, Gruissem W, Bühlmann P. Sparse graphical Gaussian modeling of the isoprenoid
gene network in *Arabidopsis thaliana*. *Genome Biology* 5:R92 (2004).
[doi:10.1186/gb-2004-5-11-r92](https://doi.org/10.1186/gb-2004-5-11-r92),
[PMC545783](https://pmc.ncbi.nlm.nih.gov/articles/PMC545783/).

The paper is © 2004 Wille et al.; licensee BioMed Central Ltd, open access under the Creative
Commons Attribution License 2.0 (<https://creativecommons.org/licenses/by/2.0>). This folder does
not contain the paper, its full text or its additional data files as published;
`figure-reproduction/published/` holds 15 panels of its figures, cut from the PDF and otherwise
unchanged, with that notice, and `package/src/ggm3/data/` holds the expression values of
Additional data file 1 as the package's example input, with the same notice.

The paper proposes a graphical Gaussian model that scales to many genes with few arrays: instead
of conditioning the correlation of two genes on all other genes, it conditions on one third gene
at a time. An edge stays when no third gene explains the correlation (the frequentist approach), or
it gets a probability θ from a latent random graph (the second approach), to which further genes
can be attached. The paper applies both to 40 genes of the two isoprenoid pathways of
*Arabidopsis* on 118 arrays, attaches 795 genes of 56 other pathways, compares with a conventional
graphical Gaussian model and with hierarchical clustering, and checks the method on simulated
scale-free networks and on yeast galactose data.

No code was published with the paper. We wrote the method from the paper's text as the Python
package [`package/`](package/) (`ggm3`), ran every analysis again from the paper's two additional
data files, and compared each table, figure panel and claim with the paper.

| Folder | Content |
| --- | --- |
| [`figure-reproduction/`](figure-reproduction/) | The Nextflow pipeline: the published values read from the PDF, the three models, the bootstrap, Table 2, the simulation, the galactose application, every panel drawn on the published one and scored, and the check against the committed outputs. |
| [`package/`](package/) | `ggm3`, the method as an installable Python package, with example data, tests and a [rendered tutorial](package/tutorial/TUTORIAL.md). |
| [`results.json`](results.json) | Every figure, table and claim of the paper, with our values and computed verdicts. |
| [`session/`](session/) | The ledger of the session that made this reproduction. |

Results page: <https://jeonglab-bcm.github.io/fossil/PMC545783/>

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

Four of the paper's eight claims hold on our run and four hold in part; none fails. The paper's own method comes back: 43 of the 44 published edges of Figure 3 are in our frequentist graph, the three panels of Figure 4 come back to 94 to 99.8 percent of their points, every statement of the text about the two modules holds, and no θ rises by more than 0.004 when the 795 genes are attached. What does not come back as printed has four causes. The supplement has 39 of the 43 genes behind the published figures. The conventional model was fitted with MIM 3.1, which is closed: ours keeps 183 of 741 edges where the paper's Fig. 1a has 178 of 903 points at 1, and 50 against 31 at a bootstrap probability of 0.8. The simulation's seed and settings are not given: on our run the conventional model is last for every γ, as published, and each area under a curve is within 0.02 of the published one, but the curves are means over other random graphs and the order of the other three methods is not the published one. The rules behind Table 2 and the 13 yeast genes are not fully stated: all five pathways of the MEP column and three of the five named yeast genes come back. One claim is contradicted in part: the hierarchical clustering does put the MEP genes near their downstream genes on our run.

## What is lost, and where we looked

Checked on 2026-12-29 and 2026-12-30:

- The paper has no code or software section and links no code. Its additional data files are the
  expression values (files 1 and 2), a description of the arrays (file 3) and a correlation picture (file 4).
- The conventional model was fitted with MIM 3.1 (`http://www.hypergraph.dk`), a closed Windows
  program by David Edwards. It is not the authors' and it is not needed for the paper's own method.
- No package by the authors for this method is on CRAN, Bioconductor, PyPI or bio.tools. GitHub and
  the authors' pages at ETH Zurich hold none; the GitHub hits only cite the paper. GGMselect is
  another team's code for another method. pcalg, from the same statistics group at ETH, implements
  the PC algorithm, which the paper names as related and different: its reference manual (version
  2.7-12) does not mention the paper or its two approaches.
- The authors' later paper on the method (Wille and Bühlmann, *Stat Appl Genet Mol Biol* 5:1, 2006,
  [doi:10.2202/1544-6115.1170](https://doi.org/10.2202/1544-6115.1170)) gives no code either. It
  gives the simulation model that this paper leaves out, which we used.
- The Wayback Machine was not searched: it answered HTTP 429 to every query from this session.
  Someone with access should look up `http://www.hypergraph.dk` and the authors' group pages of 2004.

The galactose data of Ideker et al. (2001) are not with the paper. The pipeline takes the 20
experiments from a pinned commit of the public mirror of Cytoscape's test data
(`gal.5936x20.mrna`).

## Kept local, not in the repository

`PMC545783/sources/` (git-ignored) holds the paper's PDF, its four additional data files and the
galactose file. `figure-reproduction/pipeline/fetch_inputs.sh` downloads them again and checks
their SHA-256.

## Session

`session/ledger.json` and `session/conversation.md` record the Claude Code session that made this
reproduction. It ran without a person: one kickoff prompt and no other message. The user's name,
email address and GitHub handle are masked in both files.
