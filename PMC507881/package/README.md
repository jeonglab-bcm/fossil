# combireg

Over-represented motifs in a transcription factor's ChIP targets, combinations of those motifs in a gene set, the
coherence of the genes that carry a combination, and the factors bound to them: the method of

> Kato M, Hata N, Banerjee N, Futcher B, Zhang MQ. Identifying combinatorial regulation of transcription factors
> and binding motifs. *Genome Biology* 5:R56 (2004). [doi:10.1186/gb-2004-5-8-r56](https://doi.org/10.1186/gb-2004-5-8-r56)

The authors' program was never released. This package is written from the paper and from the methods pages of its
supplementary website as the Wayback Machine holds them (it is not a port), and checked against the paper's
printed results: <!--CHECKS-->8 of the 9 combinations of Table 2 come out of its search on the paper's data, with every TF the paper prints; 128 of the 133 motifs of the website's table are in its lists; its ASD score equals the website's to 12 decimals in 39 of 70 rows; and on the authors' own gene list its TF test gives the two p-values the text prints. The p-values of the tables are close and mostly not the printed ones (21 of 133 exponents), because the authors' sequences are lost.<!--/CHECKS-->

## Install

```bash
pip install "git+https://github.com/jeonglab-bcm/fossil#subdirectory=PMC507881/package"
```

Python 3.10 or later; the only dependency is NumPy. Language: Python, by the default rule (no code of the authors
exists to follow, and the method needs no R or Bioconductor package).

## Quick start

```python
import combireg as cr

sequences = cr.read_fasta(cr.example_path("promoters.fasta"))
result = cr.find_regulation(
    sequences,
    cr.read_chip(cr.example_path("chip.csv")),            # binding p-values per factor
    cr.read_gene_sets(cr.example_path("gene_sets.csv")),  # the gene sets to explain
    cr.read_gene_list(cr.example_path("background.txt")),
    cr.read_expression(cr.example_path("expression.csv")),
)
for c in result["combinations"][:3]:
    print(c["set"], c["motifs"], c["p"], [t["tf"] for t in c["tfs"]])
```

```bash
data="$(combireg --example-path)"
combireg run "$data/promoters.fasta" --chip "$data/chip.csv" --gene-sets "$data/gene_sets.csv" \
    --background "$data/background.txt" --expression "$data/expression.csv" -o out
```

## What it does

- `single_motifs(promoters, foreground, background, ...)`: step 1. Every 6- to 9-letter word is counted on both
  strands (a palindrome once) and tested with Yates' chi-square. Kept: p < 10^-8, over-represented, at least 10
  occurrences, not a simple repeat, present in more than 25 promoters of the gene sets; the ten best, merged.
- `combinations(promoters, motifs, foreground, background, ...)`: step 2. Promoters holding one, two or three
  motifs together, tested the same way on promoter counts; redundant combinations merged.
- `asd_score(normalize_profiles(x))`: step 3, the average standard deviation score of a group of expression
  profiles. Lower is more coherent.
- `overrepresented_tfs(bound, all_promoters, promoters_with_combination)`: step 4, the hypergeometric tail.
- `find_regulation(...)`: the four steps in one call. `word_test` and `combination_test` test one word or one
  2 x 2 table; `Promoters` indexes the sequences.

The paper leaves some settings open. The defaults here are the readings that came closest to its website's tables
(see the reproduction's README): the order of the filters of step 1, what counts as a simple repeat, and standard
deviations with divisor n in the ASD score, which gives the website's scores to 12 decimals.

## Tutorial

[tutorial/TUTORIAL.md](tutorial/TUTORIAL.md): install, the example data, step 1 for one factor, all four steps
through the API and the command line, and the comparison with the expected output.

## Reproduction

[PMC507881](https://github.com/jeonglab-bcm/fossil/tree/main/PMC507881) runs this package on the paper's data
(Lee et al. 2002 ChIP p-values, SGD upstream sequences, Cho et al. 1998 expression) and compares every printed
value. The package is tested there in a fresh environment on every change.

## Licence

MIT. The example data are synthetic.
