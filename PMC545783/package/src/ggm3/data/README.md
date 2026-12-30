# Example data

| File | What it is |
| --- | --- |
| `isoprenoid_expression.csv` | Example input: expression of 39 genes of the two isoprenoid pathways of *Arabidopsis thaliana* on 118 GeneChip arrays. One column per gene, one row per array; the first column names the array. |
| `figure3_published_edges.csv` | Expected output: the 40 edges drawn in Figure 3 of the paper. Columns `a`, `b` (the two boxes of the drawing) and `panel` (`a`, `b` or `a+b`). |
| `figure3_boxes.csv` | The box of Figure 3 each gene sits in. The drawing puts some genes into one box (for example `GGPPS2,6,8,10,11,12`). Columns `gene`, `box`. |

## Where it comes from

- Input: Additional data file 1 of Wille et al., *Genome Biology* 5:R92 (2004), doi:10.1186/gb-2004-5-11-r92, with the values unchanged and the six description columns left out. The file has 39 of the 40 genes of the paper's Table 1; GGPPS7 is not in it. The paper takes the logarithm before it fits a model (`read_expression(path, log=True)`).
- Expected output: read from the vector drawing of Figure 3 in the paper's PDF by the reproduction (`PMC545783/figure-reproduction/pipeline/read_published.py`), not computed by this package. `scripts/make_example_data.py` writes all three files.
- Licence: the paper and its additional files are open access under the Creative Commons Attribution License 2.0 (CC BY 2.0, https://creativecommons.org/licenses/by/2.0). © 2004 Wille et al.; licensee BioMed Central Ltd.

## How to compare

Run the frequentist approach on the logarithm of the input at level 0.05 with the false discovery rate, replace each gene by its box, and drop pairs inside one box. 39 of the 40 published edges come back. The one that does not is HMGR2 with PPDS2. The method also draws 8 box pairs that Figure 3 does not show; the reproduction lists them.
