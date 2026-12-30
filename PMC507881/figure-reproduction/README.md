# PMC507881 figure reproduction

The paper has no figure with data: Figs 1 to 3 are a flow chart, a schematic and a hand-drawn map. Its results are
Table 1 (the motifs over-represented in each regulator's ChIP targets), Table 2 (the motif combinations of each
cell-cycle phase, with their transcription factors) and statements in the text. Its supplementary website, read
from the Wayback Machine, adds the full version of Table 1 (Web Table A), a spreadsheet of 70 combinations with
p-values and coherence scores, and the genes behind each row of Table 2. All of these are compared here.

The method is the package [`../package`](../package) (`combireg`), written from the paper and the archived methods
pages. The inputs are public: Lee et al. 2002's ChIP p-values, SGD's genome, and Cho et al. 1998's expression data.

## Results

<!--RESULTS-TABLE-->
2 exact, 9 agrees, 9 partly, 1 differs, 5 not attempted; 10 open causes. 10 results whose claims hold while the cause of their gap is open are left for a person to decide.

| Item | Verdict | Measure | Why |
| --- | --- | --- | --- |
| Fig. 1, overview of the method | not attempted | not attempted | A flow chart of the four steps. It shows no data. |
| Fig. 2, three binding mechanisms | not attempted | not attempted | A schematic of direct, piggy-back and cross binding. It shows no data. |
| Fig. 3, the regulatory map of the cell cycle | not attempted | not attempted | A hand-drawn map of the combinations of Table 2 around the cell cycle. It plots no values; the combinations themselves are compared under Table 2. |
| Table 1, the motifs listed for each regulator and gene set (27 rows, 87 motifs) | partly | 85 of 87 fields as printed | 85 of the 87 printed motifs are in our lists. The two that are not, ATAAACAA and CGCGTC for Fkh2 over all cell-cycle genes, are printed at -09, the weakest exponent the threshold of 10^-8 lets through; ours are 10^-7.1 and 10^-7.4 and fall just short. The p-values behind them depend on the exact upstream sequences, and ours are not the authors'. |
| Table 1, the exponent of each motif's p-value (87 motifs) | partly | 13 of 87 fields as printed | The p-values of step 1 depend on the exact upstream sequences and non-target sets, and ours are not the authors'. Over the 133 motifs of Web Table A ours has the printed exponent for 21 and is within one for 71; ours is weaker for 81 and stronger for 31 (mean gap +1.32). |
| Table 2, each printed combination is found by our search (9 rows) | agrees | 8 of 9 fields as printed; claims hold: c3, c5, c7 | 8 of 9 printed combinations come out of our own search, coherent and after merging. The ninth, ATAAACAA in S/G2, is missing because the motif is not in our pool: for Fkh2 over all cell-cycle genes ours is 10^-7.1 where the paper prints -09, short of the 10^-8 threshold of step 1. Given the motif, the combination passes both thresholds of step 2 and the coherence test, and TAAACAA, which contains its core, is kept in S/G2. |
| Table 2, the exponent of each combination's p-value (9 rows) | partly | 2 of 9 fields as printed | 2 of 9 exponents are as printed, 6 are within one and the largest gap is 2. For the two rows printed with a bracketed letter we compare the variant whose p-value in the authors' spreadsheet has the printed exponent, and the S/G2 value is computed with the motif given, since our search does not find it. Ours: G1: ACGCGT 10^-50.04 (a = 82, c = 17); G1: AAACGCG 10^-35.90 (a = 62, c = 14); G1: ACGCGA and CGCGAA 10^-30.18 (a = 61, c = 21); S: CGCGAA[A] and TAAACAA 10^-8.96 (a = 8, c = 9); S/G2: ATAAACAA 10^-6.05 (a = 19, c = 44); G2/M: GTAAACA and TTAGGAA 10^-6.37 (a = 10, c = 4); M/G1: TTAGGAAA 10^-7.00 (a = 14, c = 25); M/G1: TGAAACA[A] and CCAGCA 10^-8.28 (a = 8, c = 5); M/G1: AAACGC and ATAATTA 10^-5.37 (a = 9, c = 13). The counts behind each p-value are the promoters with the combination in the phase and in the background of constant genes, and neither set of ours is exactly the authors'. |
| Table 2, the over-represented TFs of each combination (9 rows) | agrees | 6 of 9 fields as printed; claims hold: c3, c5, c7 | In 6 of 9 rows our set is the printed one. In the other three ours holds every printed TF and one more: Mbp1 in the S row, Ste12 in S/G2, Swi6 in the third G1 row. The S/G2 row is computed with its motif given, since our search does not find it. The authors' own spreadsheet lists Mbp1 for the S row and Ste12 for the S/G2 row, so Table 2 prints fewer TFs than their analysis found. Swi6 in G1 has p = 1.8 x 10^-8, under the stated threshold of 10^-7; the website's G1 lists fit a threshold of 10^-8 better (12 of 13 rows against 10). |
| Table 2, the ChIP TFs of each component motif (16 motifs) | partly | 11 of 16 fields as printed | For 11 of 16 component motifs the regulators whose targets yield the motif are the printed ones. The others differ by one or two regulators: Ash1 for ACGCGA (G1 row; ours 10^-8.5 in All); Ste12 for ACGCGA (G1 row; ours 10^-10.5 in G1); Ste12 for CGCGAA (G1 row; ours 10^-11.7 in G1); Ste12 for CGCGAA (S row; ours 10^-11.7 in G1); no Fkh2 for ATAAACAA (S/G2 row); Mcm1 for GTAAACA (G2/M row; ours 10^-9.5 in G2/M). Some of ours are well past the 10^-8 threshold of step 1, so these are not all threshold cases; which of the ten best words a regulator keeps also decides. Those p-values depend on the exact upstream sequences, and ours are not the authors'. |
| Website, Web Table A: the motifs listed for all 21 regulators (33 rows, 133 motifs) | partly | 151 of 167 fields as printed | All 33 pairs of a regulator and a gene set with motifs are the website's, and 128 of its 133 motifs are in our lists. Not in ours: Fkh2 All ATAAACAA (-09, ours 10^-7.1); Fkh2 All CGCGTC (-09, ours 10^-7.4); Ash1 All AGGCAC (-09, ours 10^-7.4); Hsf1 All ACGGAAA (-09, ours 10^-7.9); Reb1 All TGAAACT (-09, ours 10^-7.9). The five missing ones are printed at -09 or -10 and ours fall just short of 10^-8. In ours and not printed (10): Fkh2 G2/M AGAAAAA (10^-8.3); Hsf1 All CGCGGA (10^-8.6); Mbp1 G1 AACGCG (10^-89.0); Mbp1 G1 AAACGCG (10^-49.8); Mcm1 G2/M GTAAACA (10^-9.5); Met4 All GCCACA (10^-9.0); Ste12 All CGCGAA (10^-9.8); Swi4 All CGCGAA (10^-41.9); Swi5 All CCAGCAA (10^-10.1); Swi5 M/G1 CCATTC (10^-8.1). 4 of these are within one order of the threshold; the other 6 are stronger, so there the rule of the ten best words and the merging decide, and our reading of those rules may differ from the authors'. The p-values depend on the exact upstream sequences, and ours are not the authors'. |
| Website, Web Table A: the exponent of each motif's p-value (133 motifs) | partly | 21 of 133 fields as printed | The p-values of step 1 depend on the exact upstream sequences and non-target sets, and ours are not the authors'. Over the 133 motifs of Web Table A ours has the printed exponent for 21 and is within one for 71; ours is weaker for 81 and stronger for 31 (mean gap +1.32). |
| Website, spreadsheet of combinations: the ASD score (70 rows) | partly | 39 of 70 fields as printed | 39 of 70 scores equal the website's to 12 decimals, which fixes the expression data and the formula. 9 rows have a published gene list: the score is the website's in all 4 whose genes are the same as ours and in 0 of the others. For the other rows no gene list was archived, so that the 31 misses come from a gene more or less is likely and not shown row by row. |
| Website, spreadsheet of combinations: the p-value to four digits (57 rows above zero) | differs | 0 of 57 fields as printed | No p-value of ours has the spreadsheet's four digits; 24 of 57 have its exponent. The spreadsheet presumably holds half the chi-square p-value (Table 2's exponents fit twice its values in 6 of 6 rows), and its values imply a background of 697 constant genes where ours has 696: with 697 and our promoter counts 14 rows come out to four digits. The rest presumably differ in the promoter counts themselves. |
| Website, spreadsheet of combinations: the over-represented TFs (70 rows) | agrees | 66 of 70 fields as printed; claims hold: c3 | 66 of 70 sets are the website's. Three of the four others are G1 rows where ours adds Stb1 or Swi6 at p between 10^-8 and 10^-7: the stated G1 threshold is 10^-7, and the website's G1 lists fit a threshold of 10^-8 better (12 of 13 rows against 10). The fourth is an M/G1 row where Rlm1 has p = 0.011 on our promoters, just above 10^-2. |
| Website, the genes with each combination of Table 2 (10 lists) | partly | 11 of 20 fields as printed | Ours has 297 of the 302 published genes and 305 genes in all; 4 of the 10 lists are the same gene for gene. The 8 extra entries of ours go away when the sequences stop at every ORF of 2001, but then only 282 of the published genes are recovered. The 5 missing entries (YHL050C, YIL162W, YPL241C) come back under no rule we tried, so what the authors' sequences held there is open. The website's lists also hold 79 genes outside the phase sets it prints, which are left out here. |
| Text: 113 regulators and 4,339 promoters | exact | 2 of 2 fields as printed |  |
| Text: 21 of the 113 regulators have over-represented motifs | agrees | 1 of 1 fields as printed | Assumed: Upstream sequences are cut from SGD's genome of 29 June 2001: 600 bp before the start codon, stopped at a neighbouring ORF only if SGD still lists that ORF in October 2003. The authors took theirs from RSA-tools, which no longer serves them; Order of the filters: p < 10^-8 and over-represented, at least 10 foreground occurrences, no simple repeat, more than 25 cell-cycle promoters with the word, then the ten best, then merging; A simple repeat is a word that repeats a unit of 1 to 3 letters for more than two full units (CAACAAC is one, CAGCAG is not); a motif is merged away when a longer listed motif containing it, or the overlap of two listed motifs, has a larger chi-square |
| Text: Fkh2 (5 x 10^-7) is far more significant than Fkh1 (4 x 10^-3) in G2/M | agrees | 1 of 3 fields as printed; claims hold: c6 | Ours gives 2.3e-07 for Fkh2 and 2.8e-03 for Fkh1 on 10 promoters; the website lists 11. As a sensitivity run, our code on the website's list gives 4.9e-07 and 3.8e-03, which round to the printed 5 x 10^-7 and 4 x 10^-3 (comparison.json, sensitivity). So the gap is one promoter, YIL162W, and not the test. Why our sequence of that gene lacks the combination is open: no rule for neighbouring ORFs that we tried brings it back. |
| Text: in S, the non-histone genes of the SBF and Fkh2 combination have Swi4, Mbp1 and Fkh2 over-represented, not Hir1 | agrees | 6 of 6 fields as printed | Assumed: Upstream sequences are cut from SGD's genome of 29 June 2001: 600 bp before the start codon, stopped at a neighbouring ORF only if SGD still lists that ORF in October 2003. The authors took theirs from RSA-tools, which no longer serves them; Order of the filters: p < 10^-8 and over-represented, at least 10 foreground occurrences, no simple repeat, more than 25 cell-cycle promoters with the word, then the ten best, then merging; A simple repeat is a word that repeats a unit of 1 to 3 letters for more than two full units (CAACAAC is one, CAGCAG is not); a motif is merged away when a longer listed motif containing it, or the overlap of two listed motifs, has a larger chi-square; The background of step 2 is the non-cell-cycle genes among the fifth of the array's 6,601 probes with the lowest standard deviation of raw intensity over Cho's 17 time points: 696 genes; The ASD score normalizes each gene's 17 raw intensities to mean 0 and SD 1 and averages over time the SD across genes, both SDs with divisor n; a combination is coherent when its score is below that of its phase's gene set (G1 0.730, S 0.793, S/G2 0.830, G2/M 0.790, M/G1 0.791) |
| Text: Met4, Swi4, Hir1 and Hir2 are over-represented for the histone promoters | exact | 4 of 4 fields as printed |  |
| Text: CGCGTC is associated with as many as nine TFs, including SBF and MBF | agrees | 1 of 2 fields as printed; claims hold: c9 | Ours lists CGCGTC for eight regulators (Ash1, Cin5, Dig1, Mbp1, Stb1, Ste12, Swi4, Swi6), the website's nine without Fkh2. For Fkh2 ours is 10^-7.4 where Web Table A prints -09, short of the 10^-8 threshold. |
| Website: Mth1 with CAGCAG and CGCGTC, and the TFs of the G1 promoters with CGCGTC | partly | 2 of 5 fields as printed | CAGCAG is in our list for Mth1 and the seven TFs of the G1 promoters with CGCGTC are the website's. The three p-values are not: ours are 0.6 x 10^-10, 3.2 x 10^-13 and 0.2 x 10^-11 where the website prints 2 x 10^-10, 2 x 10^-13 and 2 x 10^-11. They depend on the exact upstream sequences, and ours are not the authors'. |
| Text: the Yox1 motif is found in the targets of Pramila et al. and not in those of Horak et al.; 2 of 320 and 28 targets overlap | not attempted | not attempted | Neither gene list can be had as the authors used it. Horak's site still serves ranked intergenic regions, but its stated cut-off gives 357 regions for Yox1 where the paper counts 229 promoters and 320 genes, and the page that listed the genes is broken. Pramila's 28 genes are only the rows of a figure in a scanned article. |
| The paper against its own website and its own numbers | agrees | 87 of 87 motifs of Table 1 are in Web Table A with the same exponent; Web Table A lists 21 regulators, the text says 21; Web Table A lists CGCGTC for 9 regulators, the text says nine; 6 of 6 exponents of Table 2 that the spreadsheet also gives are the exponent of twice its p-value; the expected overlap of 1.5 genes between 320 and 28 targets implies 5,973 genes in all, about the size of the yeast genome. |  |
| The authors' program | not attempted | not attempted | The program was never released. The paper gives only the address of a supplementary site, which now redirects to another tool; its 42 archived pages hold methods text, tables and gene lists and no code. The method is written anew from the paper and the archived methods pages as the package combireg. |
| Python package combireg and its tutorial | agrees | combireg 0.1.0: wheel installed in a fresh environment and imported from it; tests 9 passed; tutorial 8 cells compared, 0 skipped (nondeterministic); TUTORIAL.md in sync |  |
<!--/RESULTS-TABLE-->

<!--CLAIMS-LINE-->
9 of the paper's 9 claims hold on our run. 8 of the 9 combinations of Table 2 come out of our own search and 128 of the 133 motifs of the website's table are in our lists; 21 of those p-values and 2 of Table 2's have the printed exponent. The likely cause, not proven, is that the upstream sequences and the background genes are not exactly the authors'.
<!--/CLAIMS-LINE-->

## The paper's claims

Each claim has a test that `pipeline/claims.py` runs on our own motif lists, combinations and TFs, never on the
paper's numbers.

<!--CLAIMS-->
| Claim | Where | On our run | Rests on |
| --- | --- | --- | --- |
| c1: The motifs over-represented in a regulator's ChIP targets are the known binding motifs of that regulator | Results, Table 1 | holds | table1.motifs, table1.exponents, web.tableA.motifs, web.tableA.exponents, text.tfs_with_motifs |
| c2: Cofactors share the motifs of their partners: Swi6 has the motifs of Swi4 and Mbp1, Ndd1 that of Fkh2 | Results, Table 1 and Fig. 2 | holds | table1.motifs, table2.chip_tfs |
| c3: In G1 the combinations are those of MBF and SBF, and Stb1 joins Mbp1 and Swi4 at ACGCGA | Results, Table 2 | holds | table2.found, table2.exponents, table2.tfs, web.spreadsheet.tfs, web.spreadsheet.asd, web.spreadsheet.p, web.targets |
| c4: In S phase SBF, Fkh2 and Hir1 act together, and among the non-histone genes Swi4, Mbp1 and Fkh2 are over-represented while Hir1 is not | Results, Table 2 and text | holds | text.s_phase |
| c5: In S/G2 Fkh2 and its motif are over-represented, and in G2/M the combination is Fkh1 or Fkh2 with Mcm1 and Ndd1 | Results, Table 2 | holds | table2.found, table2.exponents, table2.tfs, web.targets |
| c6: Fkh2 has a more prominent role than Fkh1 in G2/M | Results, text | holds | text.fkh |
| c7: In M/G1 the combinations are Mcm1 with its motif, Swi5 with Ste12 and Dig1, and Mcm1 with Swi4 | Results, Table 2 | holds | table2.found, table2.exponents, table2.tfs, web.targets |
| c8: Met4 is over-represented for the histone promoters, with Swi4, Hir1 and Hir2 | Results, text | holds | text.histone |
| c9: The variant CGCGTC is associated with many TFs, among them SBF and MBF | Results, text; website | holds | text.cgcgtc_tfs, web.mth1 |
<!--/CLAIMS-->

## What the code does, against the paper

| Step | The paper and its website | Ours |
| --- | --- | --- |
| Promoters | 600 bp upstream of the start codon, not overlapping coding sequence, from RSA-tools; 4,339 non-redundant promoters | The same 4,339 genes (the website's list). Sequences cut from SGD's genome of June 2001, stopped at a neighbouring ORF that SGD still lists in October 2003. RSA-tools' files of 2003 are no longer served. |
| Targets | ChIP p < 0.01 for targets, p > 0.8 for non-targets (Lee 2002) | The same, from `binding_by_gene.tsv`. |
| 1. Single motifs | Words of 6 to 9 letters; Yates chi-square on occurrences, targets in a gene set against non-targets outside the cell-cycle genes; p < 10^-8, over-represented, at least 10 occurrences, no simple repeats, in more than 25 cell-cycle promoters; top 10; merged | The same. The order of the filters, the repeat rule and the merging rule are not fully stated; ours are the readings that list most motifs of Web Table A. |
| 2. Combinations | Up to three motifs; promoters of a phase against non-cell-cycle genes with constant expression (lowest 20% of the standard deviation in Cho's data); p < 2 x 10^-5 and 8 promoters (G1: 2 x 10^-15 and 60); merged | The same. Constant genes: lowest fifth of the SD of raw intensity over all 6,601 probes, which gives 696 background genes; the website's p-values imply 697. |
| 3. Coherence | ASD score of the normalized profiles, lower than that of the phase's genes | The same, with standard deviations dividing by n. That reading gives the website's scores to 12 decimals. |
| 4. TFs | Hypergeometric tail over the 4,339 promoters; p < 10^-2 (G1: 10^-7) | The same. |

A p-value is compared the way it is printed. The tables print only the exponent, so ours is floor(log10 p). The
website's spreadsheet prints four digits and the text one; ours is held to half a unit of the last printed digit.

## What was tried for the settings the paper leaves open

`analyze.py --variant` reruns the whole analysis with one setting changed, and `compare.py` scores each against
Web Table A, Table 2 and the ten archived target lists.

<!--HYPOTHESES-->
| Reading | Web Table A motifs listed | Exponents as printed | Within one | Mean gap | Regulators with motifs | Table 2 exponents | Target genes recovered (ours in all) | Background genes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| the run that is compared | 128 of 133 | 21 | 71 | +1.32 | 21 | 2 of 9 | 297 of 302 (305) | 696 |
| p-values halved (one-sided) | 128 of 133 | 17 | 73 | +1.05 |  |  |  |  |
| non-targets with p >= 0.8 | 124 of 133 | 27 | 91 | +0.56 | 21 | 2 of 9 | 297 of 302 (305) | 696 |
| sequences stopped at every ORF of 2001 | 117 of 133 | 26 | 62 | +2.68 | 20 | 1 of 9 | 282 of 302 (282) | 696 |
| sequences never stopped at an ORF | 116 of 133 | 15 | 42 | -2.58 | 21 | 0 of 9 | 297 of 302 (316) | 696 |
| constant genes by the SD of log intensities | 128 of 133 | 21 | 71 | +1.32 | 21 | 1 of 9 | 297 of 302 (305) | 825 |
<!--/HYPOTHESES-->

No reading brings the p-values back to the printed exponents. Never stopping at a neighbouring ORF makes ours too
strong, stopping at every ORF of 2001 too weak; the rule in between recovers the target lists best and is the one
compared. Two more checks narrow the gap down. The website's spreadsheet p-values come back to four digits in
some rows once the background has 697 genes in place of our 696, which points at the gene sets and not the test. And
in a sensitivity run that feeds step 4 the authors' own gene list in place of ours, the two TF p-values printed in
the text come back, so step 4 reproduces the two printed p-values. Both are tests of a cause and count as no
agreement: `comparison.json` keeps them under `hypotheses` and `sensitivity`, apart from the results.

Session notes, which the pipeline does not rerun and no file here backs: SGD's current genome (no closer), sequences of 500, 700,
800 and 1,000 bp (worse), targets with p <= 0.01 (worse), and constant genes by coefficient of variation, range or
fold change (each further from 697 genes); the ASD score with divisor n - 1, on logs or on 15 time points (equal to
the website's in at most 4 rows); a stricter rule for simple repeats (20 regulators with motifs instead of 21).

## Layout

| Path | Content |
| --- | --- |
| `main.nf`, `nextflow.config` | The pipeline. |
| `requirements.txt` | Pinned versions of the run. |
| `results_notes.json` | What a person writes: labels, assumptions, causes, claims and the page's prose. Numbers in it are placeholders filled from the run. |
| `results.json` | The repository's results-check file: every value of ours, checked in CI by `tools/check_results.py`. |
| `published/` | The printed values (`published_values.json`) and the paper's gene lists (`gene_sets.json`). |
| `output/` | The committed outputs of the run: `analysis.json`, `comparison.json`, `claims.json`, `tables.csv`, `package.json`, `published_values.json`. |
| `pipeline/fetch_inputs.sh` | Downloads and SHA-256 checks; `--wayback` fetches the archived website. |
| `pipeline/extract_published.py` | Reads the printed values from the article and the archived website. |
| `pipeline/datasets.py`, `analyze.py` | The paper's data and the four steps on them. |
| `pipeline/compare.py`, `claims.py` | Every printed value against ours; the claims. |
| `pipeline/build_results.py`, `build_page.py`, `update_readmes.py` | `../results.json`, the results page, the tables in the READMEs. |
| `pipeline/check_results.py`, `compare_runs.py`, `check_package.py` | Copies of the paper2repro skill's checkers. |

## Run

```bash
pip install -r PMC507881/figure-reproduction/requirements.txt ./PMC507881/package
nextflow run PMC507881/figure-reproduction/main.nf --outdir results
```

CI runs this in the image `ghcr.io/jeonglab-bcm/fossil-ci@sha256:6a087f7cba05f4cb7b5e2a9f4ffe978ebb11e6dc9e9618ca0ce828eb4f1460fb`
(Python 3.12, Java, Nextflow, uv), on x86-64. The committed outputs were made on aarch64 in a build of the same
image; CI's check of a fresh x86-64 run against them is the check that the two give the same numbers. On
2026-12-30 that check passed: every output file of the x86-64 run was the same as the committed one.
The whole pipeline, downloads included, took 35 seconds on 4 cores of that machine.

## Pipeline steps

1. `FETCH`: the five inputs, each from its first address or a second one, checked by SHA-256.
2. `ARTICLE_VALUES`: Tables 1 and 2 and the numbers of the text, read again from the article and checked against `published/`.
3. `ANALYZE`: the four steps on the paper's data, and our numbers for every published motif and combination.
4. `VARIANT`: the same with one setting changed, four times.
5. `COMPARE`, `CLAIMS`: every printed value against ours; the tested readings; the claims.
6. `PACKAGE`: `check_package.py` builds the package, installs it in a fresh environment, runs its tests and its tutorial.
7. `RESULTS`, `CHECK`: `results.json` with computed verdicts, the page, and the fresh run against the committed outputs.

## Limits

- The values of the website (Web Table A, the spreadsheet, the target lists, the gene lists) are read from Wayback
  Machine captures of 2004 and 2005 and committed in `published/`. The pipeline does not fetch the captures again;
  `fetch_inputs.sh --wayback` does, slowly, and `extract_published.py --check` then compares.
- The upstream sequences are ours, not the authors'. Every p-value of steps 1 and 2 depends on them.
- The Yox1 and Yhp1 check of the text is not attempted: the two target lists it needs cannot be had as the
  authors used them.
- Fig. 3, the regulatory map, is a drawing made by hand from Table 2. It is not redrawn.
