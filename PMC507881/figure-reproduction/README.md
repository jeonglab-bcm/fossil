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
2 exact, 8 agrees, 9 partly, 2 differs, 5 not attempted; 11 open causes. 11 results whose claims hold while the cause of their gap is open are left for a person to decide.

| Item | Verdict | Measure | Why |
| --- | --- | --- | --- |
| Fig. 1, overview of the method | not attempted | not attempted | A flow chart of the four steps. It shows no data. |
| Fig. 2, three binding mechanisms | not attempted | not attempted | A schematic of direct, piggy-back and cross binding. It shows no data. |
| Fig. 3, the regulatory map of the cell cycle | not attempted | not attempted | A hand-drawn map of the combinations of Table 2 around the cell cycle. It plots no values; the combinations themselves are compared under Table 2. |
| Table 1, the motifs listed for each regulator and gene set (27 rows, 87 motifs) | partly | 86 of 87 fields as printed | 86 of the 87 printed motifs are in our lists. The one that is not, CGCGTC for Fkh2 over all cell-cycle genes, is printed at -09, the weakest exponent the threshold of 10^-8 lets through; ours is 10^-7.1 and falls just short. The p-values behind it depend on the exact upstream sequences, and ours are not the authors'. |
| Table 1, the exponent of each motif's p-value (87 motifs) | partly | 17 of 87 fields as printed | The p-values of step 1 depend on the exact upstream sequences and non-target sets, and ours are not the authors'. Over the 133 motifs of Web Table A ours has the printed exponent for 25 and is within one for 80; ours is weaker for 88 and stronger for 20 (mean gap +1.24). |
| Table 2, each printed combination is found by our search (9 rows) | agrees | 9 of 9 fields as printed | Assumed: Upstream sequences are cut from SGD's genome of 29 June 2001: 600 bp before the start codon, stopped at a neighbouring ORF only if SGD still lists that ORF in October 2003. The authors took theirs from RSA-tools, which no longer serves them; Order of the filters: p < 10^-8 and over-represented, at least 10 foreground occurrences, no simple repeat, more than 25 cell-cycle promoters with the word, then the ten best, then merging; A simple repeat is a word that repeats a unit of 1 to 3 letters for more than two full units (CAACAAC is one, CAGCAG is not); a motif is merged away when a longer listed motif containing it, or the overlap of two listed motifs, has a larger chi-square; The background of step 2 is the non-cell-cycle genes among the fifth of the array's 6,601 probes with the lowest standard deviation of raw intensity over Cho's 17 time points: 696 genes; The ASD score normalizes each gene's 17 raw intensities to mean 0 and SD 1 and averages over time the SD across genes, both SDs with divisor n; a combination is coherent when its score is below that of its phase's gene set (G1 0.730, S 0.793, S/G2 0.830, G2/M 0.790, M/G1 0.791) |
| Table 2, the exponent of each combination's p-value (9 rows) | partly | 3 of 9 fields as printed | 3 of 9 exponents are as printed, 5 are within one and the largest gap is 4 (G1: ACGCGA and CGCGAA). For the two rows printed with a bracketed letter we compare the variant whose p-value in the authors' spreadsheet has the printed exponent. Ours: G1: ACGCGT 10^-50.89 (a = 83, c = 17); G1: AAACGCG 10^-36.70 (a = 63, c = 14); G1: ACGCGA and CGCGAA 10^-32.37 (a = 63, c = 20); S: CGCGAA[A] and TAAACAA 10^-8.34 (a = 8, c = 10); S/G2: ATAAACAA 10^-5.53 (a = 19, c = 47); G2/M: GTAAACA and TTAGGAA 10^-6.37 (a = 10, c = 4); M/G1: TTAGGAAA 10^-7.30 (a = 14, c = 24); M/G1: TGAAACA[A] and CCAGCA 10^-8.28 (a = 8, c = 5); M/G1: AAACGC and ATAATTA 10^-5.37 (a = 9, c = 13). The counts behind each p-value are the promoters with the combination in the phase and in the background of constant genes, and neither set of ours is exactly the authors'. |
| Table 2, the over-represented TFs of each combination (9 rows) | agrees | 6 of 9 fields as printed; claims hold: c3, c5, c7 | In 6 of 9 rows our set is the printed one. In the other three ours holds every printed TF and one more: Swi6 in G1: ACGCGA and CGCGAA; Mbp1 in S: CGCGAA[A] and TAAACAA; Ste12 in S/G2: ATAAACAA. The authors' own spreadsheet lists Mbp1 for the S row and Ste12 for the S/G2 row, so Table 2 prints fewer TFs than their analysis found. Swi6 in G1 has p = 2.8 x 10^-8, under the stated threshold of 10^-7 and within a factor of ten of it. Whether the threshold in use was stricter cannot be told: with 10^-8 our G1 sets equal the website's in 11 of 13 rows of its spreadsheet, with 10^-7 in 10. |
| Table 2, the ChIP TFs of each component motif (16 motifs) | partly | 12 of 16 fields as printed | For 12 of 16 component motifs the regulators whose targets yield the motif are the printed ones. In the others ours has one regulator more: Ste12 for ACGCGA (G1 row; ours 10^-10.6 in G1); Ste12 for CGCGAA (G1 row; ours 10^-10.7 in G1); Ste12 for CGCGAA (S row; ours 10^-10.7 in G1); Mcm1 for GTAAACA (G2/M row; ours 10^-9.6 in G2/M). Each of these is more than an order past the 10^-8 threshold of step 1, so they are not threshold cases; which of the ten best words a regulator keeps also decides. Those p-values depend on the exact upstream sequences, and ours are not the authors'. |
| Website, Web Table A: the motifs listed for all 21 regulators (33 rows, 133 motifs) | partly | 150 of 167 fields as printed | All 33 pairs of a regulator and a gene set that the website lists have motifs in ours (33 of 33), and 127 of its 133 motifs are in our lists. Ours has 36 pairs: the others are Pdr1 All; Rap1 All; Smp1 All, whose words rest on one promoter (see the count of regulators with motifs). Not in ours (6): 5 are printed at -09 and ours fall short of 10^-8: Fkh2 All CGCGTC (-09, ours 10^-7.13); Ash1 All ACGCGA (-09, ours 10^-7.91); Ash1 All AGGCAC (-09, ours 10^-7.41); Hsf1 All ACGGAAA (-09, ours 10^-7.99); Reb1 All TGAAACT (-09, ours 10^-7.98). The other is well past the threshold: Mbp1 G1 GCGACGC (-30, ours 10^-25.2; the 10 words ours lists for the pair are all stronger, the weakest 10^-26.1). In ours and not printed (24): Fkh2 G2/M AGAAAAA (10^-8.1); Hsf1 All CGCGGA (10^-8.6); Mbp1 G1 AACGCG (10^-90.1); Mbp1 G1 AAACGCG (10^-49.8); Mbp1 G1 CGCGTTA (10^-26.1); Mcm1 G2/M GTAAACA (10^-9.6); Met4 All GCCACA (10^-9.0); Met4 All AACTGTG (10^-8.1); Pdr1 All CCACAC (10^-24.2); Pdr1 All ACCCAC (10^-23.7); Pdr1 All CACACC (10^-20.7); Pdr1 All CCCACA (10^-13.2); Pdr1 All CACCCA (10^-11.0); Rap1 All CACACC (10^-16.5); Rap1 All CCACAC (10^-14.8); Rap1 All CACCCA (10^-12.5); Rap1 All ACACCC (10^-12.3); Rap1 All ACCCAC (10^-8.2); Smp1 All ACCCAC (10^-12.5); Smp1 All CACACC (10^-9.4); Smp1 All CCCACA (10^-9.2); Ste12 All CGCGAA (10^-9.0); Swi4 All CGCGAA (10^-43.6); Swi5 All CCAGCAA (10^-9.7). 5 of these are within one order of the threshold and 19 are stronger. 13 are the words of the pairs the website does not list; for the other 11 the rule of the ten best words and the merging decide, and our reading of those rules may differ from the authors'. The p-values depend on the exact upstream sequences, and ours are not the authors'. |
| Website, Web Table A: the exponent of each motif's p-value (133 motifs) | partly | 25 of 133 fields as printed | The p-values of step 1 depend on the exact upstream sequences and non-target sets, and ours are not the authors'. Over the 133 motifs of Web Table A ours has the printed exponent for 25 and is within one for 80; ours is weaker for 88 and stronger for 20 (mean gap +1.24). |
| Website, spreadsheet of combinations: the ASD score (70 rows) | partly | 40 of 70 fields as printed | 40 of 70 scores equal the website's to 12 decimals, which fixes the expression data and the formula. 9 rows have a published gene list: the score is the website's in all 4 whose genes are the same as ours and in 0 of the others. For the other rows no gene list was archived, so that the 30 misses come from a gene more or less is likely and not shown row by row. |
| Website, spreadsheet of combinations: the p-value to four digits (57 rows above zero) | differs | 0 of 57 fields as printed | No p-value of ours has the spreadsheet's four digits; 24 of 57 have its exponent. The spreadsheet presumably holds half the chi-square p-value (Table 2's exponents fit twice its values in 6 of 6 rows), and its values imply a background of 697 constant genes where ours has 696: with 697 and our promoter counts 11 rows come out to four digits. The rest presumably differ in the promoter counts themselves. |
| Website, spreadsheet of combinations: the over-represented TFs (70 rows) | agrees | 66 of 70 fields as printed; claims hold: c3 | 66 of 70 sets are the website's. In each of the others one TF differs, and its p-value on our promoters is within a factor of ten of the threshold (10^-7 in G1, 10^-2 elsewhere): row 7 (G1), Stb1 in ours only, our p = 1.5 x 10^-8; row 8 (G1), Stb1 in ours only, our p = 8.0 x 10^-8; row 13 (G1), Swi6 in ours only, our p = 2.8 x 10^-8; row 62 (M/G1), Rlm1 on the website only, our p = 1.1 x 10^-2. Whether the G1 threshold in use was stricter than stated cannot be told: with 10^-8 our G1 sets equal the website's in 11 of 13 rows, with 10^-7 in 10. |
| Website, the genes with each combination of Table 2 (10 lists) | partly | 13 of 20 fields as printed | Ours has 301 of the 302 published genes and 309 genes in all; 4 of the 10 lists are the same gene for gene. The 8 extra entries of ours go away when the sequences stop at every ORF of 2001, but then only 286 of the published genes are recovered. Missing from ours (1): YIL162W, in the G2/M list. No rule for neighbouring ORFs that we tried brings it back, so what the authors' sequence held there is open. The website's lists also hold 79 genes outside the phase sets it prints, which are left out here. |
| Text: 113 regulators and 4,339 promoters | exact | 2 of 2 fields as printed |  |
| Text: 21 of the 113 regulators have over-represented motifs | differs | 0 of 1 fields as printed | Ours gives 24 regulators with motifs: the website's 21 and 3 more, Pdr1, Rap1, Smp1, each over all cell-cycle genes. Their 13 words are pieces of the telomeric repeat (CCACAC, ACCCAC and the like), and more than half of the occurrences of each among the regulator's targets lie in one promoter, that of YNL339C (YRF1-6, near the left end of chromosome XIV), whose upstream sequence holds a stretch of that repeat: Pdr1 CCACAC 11 of 14; Pdr1 ACCCAC 10 of 12; Pdr1 CACACC 11 of 12; Pdr1 CCCACA 9 of 11; Pdr1 CACCCA 10 of 10; Rap1 CACACC 11 of 19; Rap1 CCACAC 11 of 20; Rap1 CACCCA 10 of 18; Rap1 ACACCC 9 of 17; Rap1 ACCCAC 10 of 14; Smp1 ACCCAC 10 of 12; Smp1 CACACC 11 of 12; Smp1 CCCACA 9 of 12. Step 1 counts occurrences, not promoters. With that one promoter left out, step 1 gives 21 regulators, 21 of them the website's. So where the three come from in ours is known. Why the authors' run did not list them is not: their sequence for this gene, or their rule against simple repeats, may have differed, and neither can be had. A run of ours of 2026-12-30 gave 21, by an error of ours: it read this gene, and 134 more ORFs with introns, on the wrong strand. |
| Text: Fkh2 (5 x 10^-7) is far more significant than Fkh1 (4 x 10^-3) in G2/M | agrees | 1 of 3 fields as printed; claims hold: c6 | Ours gives 2.3e-07 for Fkh2 and 2.8e-03 for Fkh1 on 10 promoters; the website lists 11. As a sensitivity run, our code on the website's list gives 4.9e-07 and 3.8e-03, which round to the printed 5 x 10^-7 and 4 x 10^-3 (comparison.json, sensitivity). So the gap is one promoter, YIL162W, and not the test. Why our sequence of that gene lacks the combination is open: no rule for neighbouring ORFs that we tried brings it back. |
| Text: in S, the non-histone genes of the SBF and Fkh2 combination have Swi4, Mbp1 and Fkh2 over-represented, not Hir1 | agrees | 6 of 6 fields as printed | Assumed: Upstream sequences are cut from SGD's genome of 29 June 2001: 600 bp before the start codon, stopped at a neighbouring ORF only if SGD still lists that ORF in October 2003. The authors took theirs from RSA-tools, which no longer serves them; Order of the filters: p < 10^-8 and over-represented, at least 10 foreground occurrences, no simple repeat, more than 25 cell-cycle promoters with the word, then the ten best, then merging; A simple repeat is a word that repeats a unit of 1 to 3 letters for more than two full units (CAACAAC is one, CAGCAG is not); a motif is merged away when a longer listed motif containing it, or the overlap of two listed motifs, has a larger chi-square; The background of step 2 is the non-cell-cycle genes among the fifth of the array's 6,601 probes with the lowest standard deviation of raw intensity over Cho's 17 time points: 696 genes; The ASD score normalizes each gene's 17 raw intensities to mean 0 and SD 1 and averages over time the SD across genes, both SDs with divisor n; a combination is coherent when its score is below that of its phase's gene set (G1 0.730, S 0.793, S/G2 0.830, G2/M 0.790, M/G1 0.791) |
| Text: Met4, Swi4, Hir1 and Hir2 are over-represented for the histone promoters | exact | 4 of 4 fields as printed |  |
| Text: CGCGTC is associated with as many as nine TFs, including SBF and MBF | agrees | 1 of 2 fields as printed; claims hold: c9 | Ours lists CGCGTC for eight regulators (Ash1, Cin5, Dig1, Mbp1, Stb1, Ste12, Swi4, Swi6), the website's nine without Fkh2. For Fkh2 ours is 10^-7.1 where Web Table A prints -09, short of the 10^-8 threshold. |
| Website: Mth1 with CAGCAG and CGCGTC, and the TFs of the G1 promoters with CGCGTC | partly | 2 of 5 fields as printed | CAGCAG is in our list for Mth1 and the seven TFs of the G1 promoters with CGCGTC are the website's. The three p-values are not: ours are 0.4 x 10^-10, 8.3 x 10^-13, 0.2 x 10^-11 where the website prints 2 x 10^-10, 2 x 10^-13, 2 x 10^-11. They depend on the exact upstream sequences, and ours are not the authors'. |
| Text: the Yox1 motif is found in the targets of Pramila et al. and not in those of Horak et al.; 2 of 320 and 28 targets overlap | not attempted | not attempted | Neither gene list can be had as the authors used it. Horak's site still serves ranked intergenic regions, but its stated cut-off gives 357 regions for Yox1 where the paper counts 229 promoters and 320 genes, and the page that listed the genes is broken. Pramila's 28 genes are only the rows of a figure in a scanned article. |
| The paper against its own website and its own numbers | agrees | 87 of 87 motifs of Table 1 are in Web Table A with the same exponent; Web Table A lists 21 regulators, the text says 21; Web Table A lists CGCGTC for 9 regulators, the text says nine; 6 of 6 exponents of Table 2 that the spreadsheet also gives are the exponent of twice its p-value; the expected overlap of 1.5 genes between 320 and 28 targets implies 5,973 genes in all, about the size of the yeast genome. |  |
| The authors' program | not attempted | not attempted | The program was never released. The paper gives only the address of a supplementary site, which now redirects to another tool; its 42 archived pages hold methods text, tables and gene lists and no code. The method is written anew from the paper and the archived methods pages as the package combireg. |
| Python package combireg and its tutorial | agrees | combireg 0.1.0: wheel installed in a fresh environment and imported from it; tests 9 passed; tutorial 8 cells compared, 0 skipped (nondeterministic); TUTORIAL.md in sync |  |
<!--/RESULTS-TABLE-->

<!--CLAIMS-LINE-->
9 of the paper's 9 claims hold on our run. 9 of the 9 combinations of Table 2 come out of our own search and 127 of the 133 motifs of the website's table are in our lists; 25 of those p-values and 3 of Table 2's have the printed exponent. Ours finds motifs for 24 regulators where the paper counts 21. The likely cause of the p-values, not proven, is that the upstream sequences and the background genes are not exactly the authors'.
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
| 1. Single motifs | Words of 6 to 9 letters; Yates chi-square on occurrences, targets in a gene set against non-targets outside the cell-cycle genes; p < 10^-8, over-represented, at least 10 occurrences, no simple repeats, in more than 25 cell-cycle promoters; top 10; merged | The same. The order of the filters, the repeat rule and the merging rule are not fully stated; ours are the readings that listed most motifs of Web Table A when they were chosen (on 2026-12-30, before the correction described below; not searched again). |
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
| the run that is compared | 127 of 133 | 25 | 80 | +1.24 | 24 | 3 of 9 | 301 of 302 (309) | 696 |
| p-values halved (one-sided) | 127 of 133 | 32 | 89 | +0.91 |  |  |  |  |
| non-targets with p >= 0.8 | 127 of 133 | 40 | 102 | +0.43 | 24 | 3 of 9 | 301 of 302 (309) | 696 |
| sequences stopped at every ORF of 2001 | 119 of 133 | 25 | 65 | +2.59 | 20 | 2 of 9 | 286 of 302 (286) | 696 |
| sequences never stopped at an ORF | 116 of 133 | 15 | 43 | -2.37 | 24 | 0 of 9 | 301 of 302 (321) | 696 |
| constant genes by the SD of log intensities | 127 of 133 | 25 | 80 | +1.24 | 24 | 1 of 9 | 301 of 302 (309) | 825 |
<!--/HYPOTHESES-->

No reading brings the p-values back to the printed exponents. Never stopping at a neighbouring ORF makes ours too
strong, stopping at every ORF of 2001 too weak; the rule in between recovers as many published target genes as
any, with the fewest genes of its own, and is the one compared. Two readings bring more exponents to the printed
value than the compared run does: non-targets with p >= 0.8, and one-sided p-values (the table above). Most
exponents still differ under both, and the compared run keeps what the paper states, p > 0.8 and the two-sided
test. Two more checks narrow the gap down. The website's spreadsheet p-values come back to four digits in
some rows once the background has 697 genes in place of our 696, which points at the gene sets and not the test. And
in a sensitivity run that feeds step 4 the authors' own gene list in place of ours, the two TF p-values printed in
the text come back, so step 4 reproduces the two printed p-values. Both are tests of a cause and count as no
agreement: `comparison.json` keeps them under `hypotheses` and `sensitivity`, apart from the results.

Session notes of 2026-12-30, which the pipeline does not rerun and no file here backs: SGD's current genome (no closer), sequences of 500, 700,
800 and 1,000 bp (worse), targets with p <= 0.01 (worse), and constant genes by coefficient of variation, range or
fold change (each further from 697 genes); the ASD score with divisor n - 1, on logs or on 15 time points (equal to
the website's in at most 4 rows); a stricter rule for simple repeats (20 regulators with motifs instead of the 21
of that run). All of them were made before the correction described next, on upstream sequences that were wrong
for some genes, and none was repeated on the corrected sequences.

## A correction to our own code (2026-12-31)

SGD's list of ORFs gives every exon of a gene with introns, as in
`ORFN:YAL001C TFC3, Chr I from 147591-147660,147751-151163, reverse complement`. The first version of
`pipeline/datasets.py` stopped reading at the first exon and took the rest of the line, "reverse complement"
included, as a comment. In the release of June 2001 that the sequences are cut from, 294 of 6,357 ORFs were read
too short, and the 135 of them on the reverse strand were read on the forward strand, so their upstream sequence
was taken from the wrong side of the gene. Of the 4,339 promoters, 137 had a wrong sequence: 95 whose own ORF was
misread and 42 next to one.

The reader now takes every interval and the orientation, and stops with an error at a header it cannot read.
`pipeline/test_datasets.py` holds the regression tests, on headers copied from the releases of 2001 and 2003
(`pytest PMC507881/figure-reproduction/pipeline/test_datasets.py`; the pipeline does not run them). Every output
was made again. What changed, the first run against the corrected one:

| | Before | Corrected |
| --- | --- | --- |
| Table 1, motifs listed | 85 of 87 | 86 of 87 (ATAAACAA for Fkh2 came back) |
| Table 1, exponents as printed | 13 of 87 | 17 of 87 |
| Web Table A, motifs listed | 128 of 133 | 127 of 133 |
| Web Table A, exponents as printed; within one | 21; 71 | 25; 80 |
| Motifs of ours that the website does not print | 10 | 24 |
| Regulators with motifs (the paper: 21) | 21 | 24 |
| Table 2, combinations found by our search | 8 of 9 | 9 of 9 |
| Table 2, exponents as printed; within one; largest gap | 2; 6; 2 | 3; 5; 4 |
| Table 2, ChIP TFs of the component motifs | 11 of 16 | 12 of 16 |
| Spreadsheet, ASD scores | 39 of 70 | 40 of 70 |
| Spreadsheet, p-values to four digits once the background has 697 genes | 14 of 57 | 11 of 57 |
| Spreadsheet, G1 TF sets equal with a threshold of 10^-8; of 10^-7 | 12; 10 of 13 | 11; 10 of 13 |
| Target lists, published genes recovered (ours in all) | 297 of 302 (305) | 301 of 302 (309) |
| Claims that hold | 9 of 9 | 9 of 9 |

Most counts moved toward the paper. Some moved away, and they are reported as they are. The count of regulators
with motifs no longer equals the paper's 21: the earlier agreement came from the error. The three extra
regulators (Pdr1, Rap1, Smp1) get their words from the one promoter of YNL339C, whose corrected upstream sequence
holds a stretch of the telomeric repeat; without that promoter step 1 gives the website's 21 regulators
(`analysis.json`, `single.without_one_promoter`). Why the authors' run did not list them is open. One motif of
Web Table A left our lists (GCGACGC for Mbp1 in G1 is now weaker than the ten words kept for that pair). The largest gap
of a Table 2 exponent grew from 2 to 4, and ours now lists 24 motifs that the website does not print, 13 of
them the words of the three extra regulators. And two readings that had some support lost part of it: the background of
697 genes, and a G1 threshold of 10^-8.

The settings found by search (the order of the filters of step 1, the rule for simple repeats, the rule for
neighbouring ORFs, the definition of the constant genes) were chosen on the first, wrong sequences. They were
kept as they were and not searched again, so that the correction changes one thing.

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
| `pipeline/test_datasets.py` | Regression tests of the reader of SGD's ORF list (pytest; not run by the pipeline). |
| `pipeline/compare.py`, `claims.py` | Every printed value against ours; the claims. |
| `pipeline/build_results.py`, `build_page.py`, `update_readmes.py` | `../results.json`, the results page, the tables in the READMEs. |
| `pipeline/check_results.py`, `compare_runs.py`, `check_package.py` | Copies of the paper2repro skill's checkers. |

## Run

```bash
pip install -r PMC507881/figure-reproduction/requirements.txt ./PMC507881/package
nextflow run PMC507881/figure-reproduction/main.nf --outdir results
```

CI runs this in the image `ghcr.io/jeonglab-bcm/fossil-ci@sha256:6a087f7cba05f4cb7b5e2a9f4ffe978ebb11e6dc9e9618ca0ce828eb4f1460fb`
(Python 3.12, Java, Nextflow, uv), on x86-64. CI's check of a fresh x86-64 run against the committed outputs is
the check that the two machines give the same numbers. On 2026-12-30 that check passed for the outputs of that
day, made on aarch64 in a build of the same image, and the whole pipeline, downloads included, took 35 seconds on
4 cores. The outputs committed now were made again on 2026-12-31, after the correction above, on aarch64 in a
local Python 3.12 environment with the pinned versions, not in the image. They have not been checked on x86-64
yet: the next CI run is that check.

## Pipeline steps

1. `FETCH`: the five inputs, each from its first address or a second one, checked by SHA-256.
2. `ARTICLE_VALUES`: Tables 1 and 2 and the numbers of the text, read again from the article and checked against `published/`.
3. `ANALYZE`: the four steps on the paper's data, our numbers for every published motif and combination, and step 1 again without the promoter of YNL339C (a test of a cause, not a result).
4. `VARIANT`: the same with one setting changed, four times.
5. `COMPARE`, `CLAIMS`: every printed value against ours; the tested readings; the claims.
6. `PACKAGE`: `check_package.py` builds the package, installs it in a fresh environment, runs its tests and its tutorial.
7. `RESULTS`, `CHECK`: `results.json` with computed verdicts, the page, and the fresh run against the committed outputs.

## Limits

- The values of the website (Web Table A, the spreadsheet, the target lists, the gene lists) are read from Wayback
  Machine captures of 2004 and 2005 and committed in `published/`. The pipeline does not fetch the captures again;
  `fetch_inputs.sh --wayback` does, slowly, and `extract_published.py --check` then compares.
- The upstream sequences are ours, not the authors'. Every p-value of steps 1 and 2 depends on them.
- Ours finds motifs for 24 regulators, the paper for 21. Where the three extra come from is known (one promoter);
  why the authors' run lacks them is not.
- The settings found by search were chosen before our reader of SGD's ORF list was corrected, and were not
  searched again on the corrected sequences.
- The Yox1 and Yhp1 check of the text is not attempted: the two target lists it needs cannot be had as the
  authors used them.
- Fig. 3, the regulatory map, is a drawing made by hand from Table 2. It is not redrawn.
