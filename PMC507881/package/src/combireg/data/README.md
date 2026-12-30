# Example data

Synthetic, made by `scripts/make_example_data.py` (seed 20040728). No real measurement is in these files.
Licence: the package's (MIT).

| File | Content |
| --- | --- |
| `promoters.fasta` | 400 promoters of 300 random bases, g001 to g400. Three motifs are written in: AACGCGT into g001 to g030, GTAAACA into g011 to g040, CCAGCAA into g041 to g070, twice each. |
| `chip.csv` | Binding p-values of three made-up factors TFA, TFB and TFC for every promoter: 0.001 where the factor binds (its 30 promoters with the motif and 5 without), 0.81 to 0.99 elsewhere. |
| `gene_sets.csv` | Two gene sets: `early` (g001 to g040) and `late` (g041 to g080). |
| `background.txt` | The background of the combination step: g201 to g400. |
| `expression.csv` | Ten time points for every gene. Genes with a planted motif follow a sine (early) or cosine (late) profile with noise; the others are noise. |
| `expected.json` | What the method must give on these files, computed in the script without the package: counts by `str.find`, the chi-square and the hypergeometric tail from their formulas. |
