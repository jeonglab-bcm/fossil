# PMC1800866: Predicting zinc binding at the proteome level (Passerini et al. 2007)

Passerini A, Andreini C, Menchetti S, Rosato A, Frasconi P. Predicting zinc binding at the proteome level.
*BMC Bioinformatics* 8:39 (2007).
[doi:10.1186/1471-2105-8-39](https://doi.org/10.1186/1471-2105-8-39) ·
[PMC1800866](https://pmc.ncbi.nlm.nih.gov/articles/PMC1800866/) · issue #19

The paper is © 2007 Passerini et al., licensee BioMed Central, under
[CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). In keeping with the rest of this repository,
this folder does not contain the paper, its full text or its supplements; the pipeline downloads them.
`figure-reproduction/published/` holds the paper's nine figures (the JPEGs PMC serves, and Figs 3 to 6
rendered at 600 dpi from the PDF) for comparison, redistributed under CC BY 2.0 with the attribution above.

The authors' predictor (Zinc Finder, C++) is lost. We implemented the SP-SVM from the paper's text as the
Python package [`package/`](package/) (`spsvm`) and reran it on the paper's own evaluation sets
(Additional file 1: every residue, label, LOO set and CV fold, and the tuned parameters).

| Folder | Content |
| --- | --- |
| [`figure-reproduction/`](figure-reproduction/) | Tables 1 to 3 and Figs 1 and 2 from today's PDB files; the LOO and five-fold CV of Figs 3 to 6 with our profiles; the proteome sample scan; Figs 8 and 9's probabilities; Nextflow pipeline and cluster scripts. |
| [`package/`](package/) | `spsvm`, the SP-SVM as an installable Python package, with example data, tests and an [executed tutorial](package/tutorial/TUTORIAL.md). |
| [`results.json`](results.json) | Every figure panel, table and number of the paper, with our values and computed verdicts. |
| [`session/`](session/) | The ledger of the session that made this reproduction. |

Results page: <https://jeonglab-bcm.github.io/fossil/PMC1800866/>

## Results

<!-- generated from results.json by check_results.py --markdown; summary below -->

39 results: 2 exact, 9 agree, 17 partly agree, 0 inconclusive, 6 differ, 5 not attempted
(`python3 figure-reproduction/pipeline/check_results.py results.json --markdown` prints the full table). Of the
paper's sixteen conclusions (`claims` in `results.json`), nine hold on our run, five hold partly and two fail.

| Result | Verdict | Ours against the paper |
| --- | --- | --- |
| Main claim: gated beats local | exact | Yes in LOO and CV, overall, and in LOO on C and on H; paired DeLong test on the same residues p = 1.1e-8 (LOO) and 1.3e-12 (CV) (9 of 9 printed comparisons; the CV comparisons on C and on H, which the paper shows only in Figs 4b and 4c, are scored against the published curves in claim c2) |
| LOO, AUC | partly | 0.893 ± 0.007 and 0.913 ± 0.007 against 0.895 ± 0.007 and 0.914 ± 0.006 |
| LOO, AURPC | partly | 0.678 and 0.709 against 0.590 and 0.633 |
| CV, AUC and AURPC | partly | AUC 0.852 and 0.877 against 0.867 and 0.890; AURPC 0.494 and 0.552 against 0.428 and 0.500 |
| SPCHDE-SVM: global, D and E | partly | LOO D and E AUC 0.74 ± 0.03 and 0.70 ± 0.06 as printed; CV 0.70 and 0.63 against 0.73 and 0.65. 'Global performances almost unchanged': the AUC is within 0.01 (0.904 and 0.873 against SPCH's 0.913 and 0.877), the AURPC over all four residue types is not (0.651 and 0.482 against 0.709 and 0.552); D and E are better than random in both tests, so the paragraph's conclusion (c14) holds partly |
| Protein level | exact | Zn4 chains easiest, in LOO and CV; SPCHDE above SPCH on Zn3 chains in both, as the text says. That it is the only difference (claim c12) holds in LOO but not in CV by the point estimates, where Zn1 (-0.052) and Zn4 (-0.031) change by more than Zn3 gains (+0.022); both exceed the gain by less than twice the bootstrap spread of the changes (SD 0.039 for Zn1, 0.013 for Zn4, 0.010 for Zn3), so the CV difference is within the noise of these areas |
| Table 1 | partly | 11 of 21 values; the 11 multiple-site-type counts exactly (counting every N, O, S atom instead: 452 sites, 29 ligands of other residue types, 1 of the 11 counts); 450 sites in 295 chains against 464 in 305 |
| Tables 2 and 3, Fig. 2 | partly | Short where Table 1 is, mostly in Zn4. The 9 chains Additional file 1 does not list, with 1H79, account for the 10 missing chains, but which sites they hold cannot be tested; a wider ligand cutoff (3.2 or 3.5 Å) adds no site. The Table 2 sentences hold on our sites. 'Most structural sites are two semi-patterns 8 to 29 apart' holds by two sites: 115 of our 227 Zn4 sites (50.7%). Catalytic sites are mostly SL or LS (80 of 124). 'Interface sites are observed as a single semi-pattern in each chain' (c10), with Table 1's interface sites (Zn2): 25 of our 63 Zn2 sites, and 25 of 65 in the paper's own Fig. 2a, so the sentence fails on the paper's data as on ours. The Fig. 2 semi-pattern covers most sites and chains (73% and 86%) |
| Fig. 1 | agrees (reviewed) | 95% (a) and 87% (b) of our curve within 2 px of the published one (100% and 99% the other way), against the repository's 90% mark; best control 62% and 47%. Fig. 1 is a 600 × 287 raster at 87 ppi, so 2 px is about 7 times looser than for Figs 3 to 6, and (a) agrees only at that tolerance: at 1 px it scores 66%, below the mark. Our (b) runs about 1% low (scaled by 1.01 it scores 97%); why is open. The verdicts rest on definitions the paper does not give (C and H residues, separation as the residues between, P(X\|Y) over pairs), found by scoring alternatives: the next best scores 62% and 43%. The text's description of the curves (highest peak below 3, a small one near 20, a nonzero residual correlation; claim c13) holds on ours and on the published trace. The review of #42 sets (b) from partly to agrees, so the figure agrees |
| Figs 3 to 6 | partly (nine panels), agrees (Fig. 4, reviewed) | Compared as numbers with the published vector curves: 2 to 23 of 10 to 40 values per panel (precision at recall 0.1 to 0.9 and the area, each series) within 0.02. This 'partly' counts value fields only and cannot tell our curves from wrong or near-miss ones: on Figs 3b and 6c a wrong input (the other test's curves) matches as many values as ours (4 and 6), and drawn on the published frame, where the worst series of ours has 5% to 28% of its pixels within 2 px of its own published series, every panel scores no better than a near-miss control (inconclusive by the pixel rule) and Fig. 4a no better than a wrong input (0.0468 against 0.0474: differs). On the CV panels the best of our training variants matches at most 7 to 29 values. 'Consistently outperforms' (c2), read as the gated curve nowhere more than 0.02 below the local one (the paper's own curves pass; at every level they do not, dipping 0.003 below at 1 level of Fig. 3c and 3 of Fig. 4c), holds partly: ours falls 0.053 below on Fig. 3c. The review of #42 sets Fig. 4's three panels to agrees, judging the gaps to be noise rather than performance, and keeps Fig. 3 at partly with the note that our curves run above the published ones (18, 19 and 15 of the 20 value fields of a, b and c) |
| Human proteome | differs | About 2,010 (95% interval 1,812 to 3,083) zinc proteins from a 300-protein sample, against 2,833; 59% (53% to 65%) of the 3,207 previously identified proteins confirmed, against 70% |
| Ubiquitin proteases and ADAM-TS | differs | 2 of 65 proteases with all four cysteines of CX2CX(43-50)CX2C above 0.7, against about 50 (c15 partly: the later 2HD5 structure has the site); in ADAM-TS 13 of 25 get only the first two histidines (third mean 0.21 against 0.32), so 'only a part of the pattern' (c16) holds |
| Figs 8 and 9 | differs | Fig. 8: the same four cysteines ranked highest, at lower probabilities (CZIB 0.81, 0.82, 0.48, 0.54 against 0.90, 0.98, 0.67, 0.82); only two above 0.7, so the protein is not called |
| Fig. 8, our model on the paper's template | differs | Built on 1ZSO, the template the paper names (28% identity; Modeller 6v2 needs a licence key, so the model keeps the template's backbone and CB and scans the cysteine rotamers). Three of the four cysteines come together (Cys33, Cys36, Cys67, within 7.5 Å CB-CB), the fourth stays 11.29 Å from Cys33 and 10.65 Å from Cys36, and 8.09 Å away at the closest rotamers; in the 2018 crystal structure 5ZLQ the widest pair is 6.39 Å and all four hold the zinc. Superposed on 5ZLQ the model is 0.40 to 1.12 Å out at the first three cysteines and 6.56 Å out at the fourth, and its backbone is 4.98 Å out over residues 65 to 72 against 2.26 Å elsewhere: the template is a zinc-free homologue with no cysteine at any of the four positions, so the loop that carries the last ligand is not held in place. Whether Modeller's loop refinement closes the gap is untested |
| Later structures | agrees | 5ZLQ (2018) binds zinc with the three cysteines of Fig. 8 the paper predicted and the fourth it proposed; 2HD5 has the UBP family's CX2CX43CX2C site |
| Text arithmetic | agrees | 46 of 48 claims come back exactly from the paper's own tables, figures and Additional file 3, the significance statements included, plus one rounding slip of the paper's (Table 2); one statement does not hold on the paper's own figure (interface sites: 25 of 65 Zn2 sites in Fig. 2a) |
| Fig. 7, reliability counts | not attempted | Need the per-protein reliability levels in Andreini et al. 2006's Supporting Information; the publisher answered HTTP 403 to this session's scripted client, and why was not established |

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

Kept local and gitignored: `sources/` (the paper, its supplements, the structures and the human proteome),
`work/` (the BLAST database, PSSMs, Slurm logs and scratch runs) and `.venv/`.
