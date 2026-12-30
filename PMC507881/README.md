# PMC507881: Combinations of transcription factors and binding motifs in the yeast cell cycle (Kato et al. 2004)

Kato M, Hata N, Banerjee N, Futcher B, Zhang MQ. Identifying combinatorial regulation of transcription factors and
binding motifs. *Genome Biology* 5:R56 (2004). [doi:10.1186/gb-2004-5-8-r56](https://doi.org/10.1186/gb-2004-5-8-r56) ·
[PMC507881](https://pmc.ncbi.nlm.nih.gov/articles/PMC507881/)

The paper is © 2004 Kato et al., licensee BioMed Central: an Open Access article whose verbatim copying and
redistribution are permitted with its notice and URL. That is not a licence to adapt, so this folder does not
contain the paper, its text or its figures. It holds the printed values that are compared: the motifs, exponents,
gene lists and scores of the article's Tables 1 and 2 and of its supplementary website, in
`figure-reproduction/published/`, read by `extract_published.py`.

The paper looks for transcription factors that act together through the yeast cell cycle. It takes the ChIP
targets of 113 regulators (Lee et al. 2002), finds the 6- to 9-letter words over-represented in their promoters,
looks for combinations of those motifs in the genes of each cell-cycle phase (Spellman et al. 1998), keeps the
combinations whose genes are expressed together (Cho et al. 1998), and lists the regulators bound to them. It
released no program. Its supplementary site, `http://rulai.cshl.org/kato/S00/`, now redirects to another tool;
the Wayback Machine holds 42 pages of it from 2004 and 2005, with the methods in more detail, the gene lists and
more tables, and no code. We wrote the method anew as the Python package [`package/`](package/) (`combireg`), ran
it on the same public data and compared every printed motif, exponent, combination and statement.

| Folder | Content |
| --- | --- |
| [`figure-reproduction/`](figure-reproduction/) | The Nextflow pipeline: the downloads, the four steps on the paper's data, the comparison with every printed value, the claims, the checks. |
| [`package/`](package/) | `combireg`, the method as an installable Python package, with example data, tests and an [executed tutorial](package/tutorial/TUTORIAL.md). |
| [`results.json`](results.json) | Every table and statement of the paper and its website, with our values and computed verdicts. |
| [`session/`](session/) | The ledger of the session that made this reproduction. |

## Was the software lost?

Checked on 2026-12-30, before any reproduction work.

- The paper's only link, the supplementary site, answers but redirects to ESEfinder, an unrelated tool, as do the
  folders above it.
- The Wayback Machine lists 42 captures under `rulai.cshl.org/kato/` (2004-08-14 to 2005-01-18). All were read:
  methods pages, gene lists, Web Table A, a spreadsheet of combinations, ten target lists and formula images. No
  program, script or archive. One linked file, `single02.xls`, was never captured.
- The Zhang lab's current pages and the first author's later pages hold no code for this paper. The successor,
  MotifCombinator (Kato and Tsunoda 2007), is a different method and was a web server whose host no longer
  resolves.
- GitHub, PyPI, Bioconda, CRAN, Bioconductor and bio.tools hold nothing under the paper's title, DOI or PMCID. Of
  116 citing papers in Europe PMC, none used or obtained the program.
- Not checked: SourceForge and the Google Code archive (their searches refused this machine).

## Results

<!-- summary from results.json (check_results.py); the full table, with the causes: figure-reproduction/README.md -->

<!--RESULTS-SUMMARY-->
2 exact, 11 agrees, 10 partly, 1 differs, 5 not attempted; 10 open causes. 10 results whose claims hold while the cause of their gap is open are left for a person to decide.

| Item | Verdict | Measure |
| --- | --- | --- |
| Fig. 1, overview of the method | not attempted | not attempted |
| Fig. 2, three binding mechanisms | not attempted | not attempted |
| Fig. 3, the regulatory map of the cell cycle | not attempted | not attempted |
| Table 1, the motifs listed for each regulator and gene set (27 rows, 87 motifs) | partly | 85 of 87 fields as printed |
| Table 1, the exponent of each motif's p-value (87 motifs) | partly | 13 of 87 fields as printed |
| Table 2, each printed combination is found by our search (9 rows) | agrees | 8 of 9 fields as printed; claims hold: c3, c5, c7 |
| Table 2, the exponent of each combination's p-value (9 rows) | partly | 2 of 9 fields as printed |
| Table 2, the over-represented TFs of each combination (9 rows) | agrees | 6 of 9 fields as printed; claims hold: c3, c5, c7 |
| Table 2, the ChIP TFs of each component motif (16 motifs) | partly | 11 of 16 fields as printed |
| Website, Web Table A: the motifs listed for all 21 regulators (33 rows, 133 motifs) | partly | 151 of 167 fields as printed |
| Website, Web Table A: the exponent of each motif's p-value (133 motifs) | partly | 21 of 133 fields as printed |
| Website, spreadsheet of combinations: the ASD score (70 rows) | partly | 39 of 70 fields as printed |
| Website, spreadsheet of combinations: the p-value to four digits (57 rows above zero) | differs | 0 of 57 fields as printed |
| Website, spreadsheet of combinations: the over-represented TFs (70 rows) | agrees | 66 of 70 fields as printed; claims hold: c3 |
| Website, the genes with each combination of Table 2 (10 lists) | partly | 11 of 20 fields as printed |
| Our step 4 on the website's own target lists: the over-represented TFs of Table 2 (9 rows) | agrees | 6 of 9 fields as printed; claims hold: c3, c5, c7 |
| Our step 4 on the website's G2/M list: the p-values of Fkh2 and Fkh1 printed in the text | agrees | 2 of 2 fields as printed |
| Our step 4 on the website's S list: the TFs of the non-histone genes | agrees | 4 of 4 fields as printed |
| Text: 113 regulators and 4,339 promoters | exact | 2 of 2 fields as printed |
| Text: 21 of the 113 regulators have over-represented motifs | agrees | 1 of 1 fields as printed |
| Text: Fkh2 (5 x 10^-7) is far more significant than Fkh1 (4 x 10^-3) in G2/M | agrees | 1 of 3 fields as printed; claims hold: c6 |
| Text: in S, the non-histone genes of the SBF and Fkh2 combination have Swi4, Mbp1 and Fkh2 over-represented, not Hir1 | partly | 3 of 6 fields as printed |
| Text: Met4, Swi4, Hir1 and Hir2 are over-represented for the histone promoters | exact | 4 of 4 fields as printed |
| Text: CGCGTC is associated with as many as nine TFs, including SBF and MBF | agrees | 1 of 2 fields as printed; claims hold: c9 |
| Website: Mth1 with CAGCAG and CGCGTC, and the TFs of the G1 promoters with CGCGTC | partly | 2 of 5 fields as printed |
| Text: the Yox1 motif is found in the targets of Pramila et al. and not in those of Horak et al.; 2 of 320 and 28 targets overlap | not attempted | not attempted |
| The paper against its own website and its own numbers | agrees | 87 of 87 motifs of Table 1 are in Web Table A with the same exponent; Web Table A lists 21 regulators, the text says 21; Web Table A lists CGCGTC for 9 regulators, the text says nine; 6 of 6 exponents of Table 2 that the spreadsheet also gives are the exponent of twice its p-value; the expected overlap of 1.5 genes between 320 and 28 targets implies 5,973 genes in all, about the size of the yeast genome. |
| The authors' program | not attempted | not attempted |
| Python package combireg and its tutorial | agrees | combireg 0.1.0: wheel installed in a fresh environment and imported from it; tests 9 passed; tutorial 8 cells compared, 0 skipped (nondeterministic); TUTORIAL.md in sync |
<!--/RESULTS-SUMMARY-->

<!--CLAIMS-LINE-->
8 of the paper's 9 claims hold on our run: c4 holds in part. 8 of the 9 combinations of Table 2 come out of our own search and 128 of the 133 motifs of the website's table are in our lists; 21 of those p-values and 2 of Table 2's have the printed exponent, because the upstream sequences and the background genes are not exactly the authors'.
<!--/CLAIMS-LINE-->

## What is kept local

`sources/` (the article, the downloaded data and the archived website pages), `work/` (scratch runs) and `.venv/`
are git-ignored. `figure-reproduction/pipeline/fetch_inputs.sh` downloads every input again and checks its SHA-256.
