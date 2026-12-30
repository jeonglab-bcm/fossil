<!-- Generated from tutorial.ipynb by check_package.py --write. Do not edit by hand. -->

# ggm3 tutorial

`ggm3` builds a sparse gene network from expression data. For every pair of genes it looks at each third gene in turn and asks whether that gene explains the correlation of the pair. A pair keeps its edge only when no third gene explains it. The package gives two versions of the answer: an edge from a test (the frequentist approach) and an edge probability θ (the latent random graph approach).

The method is from:

> Wille A, Zimmermann P, Vranová E, Fürholz A, Laule O, Bleuler S, Hennig L, Prelić A, von Rohr P, Thiele L, Zitzler E, Gruissem W, Bühlmann P. Sparse graphical Gaussian modeling of the isoprenoid gene network in *Arabidopsis thaliana*. *Genome Biology* 5:R92 (2004). doi:10.1186/gb-2004-5-11-r92

The authors' code was never released. The package is written from the paper's text.

## 1. Install

Install the package from its folder in the repository:

```bash
pip install "git+https://github.com/jeonglab-bcm/fossil#subdirectory=PMC545783/package"
```

Or with uv:

```bash
uv pip install "git+https://github.com/jeonglab-bcm/fossil#subdirectory=PMC545783/package"
```

It needs Python 3.10 or later, NumPy and SciPy. This notebook was run in a fresh environment with the package installed from its wheel. Check the version:

```python
import ggm3

print("ggm3", ggm3.__version__)
```

```text
ggm3 0.1.0
```

## 2. The example input

The package ships the paper's own data: the expression of 39 genes of the two isoprenoid pathways of *Arabidopsis thaliana* on 118 GeneChip arrays (Additional data file 1 of the paper, CC BY 2.0). `ggm3.example_path()` returns its location. There is one column per gene and one row per array.

```python
path = ggm3.example_path("isoprenoid_expression.csv")
lines = path.read_text().splitlines()
header = lines[0].split(",")
print(len(lines) - 1, "arrays;", len(header) - 1, "genes")
print("first genes:", ", ".join(header[1:7]))
for line in lines[1:4]:
    print(",".join(line.split(",")[:7]))
```

```text
118 arrays; 39 genes
first genes: AACT1, AACT2, CMK, DPPS1, DPPS2, DPPS3
c1,729.4,2226.4,1254.6,104.1,6201.6,8.4
c2,1088,2150.8,1188.3,130.2,6820.4,5.8
c3,273.6,4128.1,843,74.4,5.7,8
```

## 3. Run the method

`read_expression` reads the table; `log=True` takes the logarithm, as the paper does. `pair_table` runs both approaches and returns one row per pair of genes.

```python
names, x = ggm3.read_expression(path, log=True)
rows = ggm3.pair_table(names, x, alpha=0.05)

edges = [r for r in rows if r["edge"]]
print(len(rows), "pairs;", len(edges), "with an edge;", sum(r["theta"] > 0.5 for r in rows), "with theta above 0.5")
print()
print(f"{'pair':<16}{'correlation':>12}{'explained by':>14}{'adjusted p':>12}{'theta':>8}")
for r in sorted(edges, key=lambda r: r["p_adjusted"])[:8]:
    print(f"{r['gene_a'] + ' - ' + r['gene_b']:<16}{r['correlation']:>12.3f}{r['explained_by']:>14}"
          f"{r['p_adjusted']:>12.2e}{r['theta']:>8.3f}")
```

```text
741 pairs; 48 with an edge; 164 with theta above 0.5

pair             correlation  explained by  adjusted p   theta
PPDS1 - PPDS2          0.905         DPPS2    2.20e-15   1.000
CMK - MCT              0.786           DXR    3.47e-08   1.000
FPPS2 - MPDC1          0.804         AACT2    3.47e-08   1.000
DXR - UPPS1           -0.737           CMK    4.39e-07   1.000
AACT2 - MPDC1          0.785         FPPS2    2.53e-06   1.000
HDS - MECPS            0.779           DXR    2.53e-06   1.000
AACT2 - MK             0.780         MPDC1    5.59e-06   1.000
DXR - MCT              0.760           CMK    5.59e-06   1.000
```

`explained by` is the third gene that comes closest to explaining the pair. An edge is drawn because even that gene does not explain it.

The same numbers are available as arrays, one function for each approach:

```python
graph = ggm3.frequentist_graph(x, alpha=0.05)
latent = ggm3.latent_graph(x)
i, j = names.index("AACT2"), names.index("MK")
print("AACT2 - MK: edge", bool(graph["adjacency"][i, j]), "theta", round(float(latent["theta"][i, j]), 3))
print("theta converged after", latent["iterations"], "iterations")
```

```text
AACT2 - MK: edge True theta 1.0
theta converged after 17 iterations
```

## 4. Compare with the expected output

The expected output ships with the package: the 40 edges drawn in Figure 3 of the paper, read from the paper's PDF. It does not come from this package, so a match is a real check. Figure 3 puts some genes into one box, so each gene is replaced by its box first.

```python
box = {r["gene"]: r["box"] for r in ggm3.read_edges(ggm3.example_path("figure3_boxes.csv"))}
ours = {tuple(sorted((box[r["gene_a"]], box[r["gene_b"]]))) for r in edges if box[r["gene_a"]] != box[r["gene_b"]]}
published = {tuple(sorted((r["a"], r["b"]))) for r in ggm3.read_edges(ggm3.example_path("figure3_published_edges.csv"))}

shared = published & ours
print(f"{len(shared)} of {len(published)} edges of Figure 3 are found")
print("not found:", ", ".join(" - ".join(e) for e in sorted(published - ours)))
print("ours, not in Figure 3:", len(ours - published))
assert len(shared) >= 39
```

```text
39 of 40 edges of Figure 3 are found
not found: HMGR2 - PPDS2
ours, not in Figure 3: 8
```

One published edge does not come back, and the method draws 8 box pairs that Figure 3 does not show. The reproduction looks at both.

## 5. From the command line

The same method runs as `ggm3`. Without `-o` it writes the CSV to standard output; `--edges-only` keeps the pairs with an edge.

```python
!ggm3 "{path}" --log --edges-only | head -n 6
```

```text
gene_a,gene_b,correlation,explained_by,p_max,p_adjusted,edge,theta
AACT1,HMGR1,0.611802,MECPS,2.29336e-06,0.000121384,1,0.999996
AACT1,MECPS,-0.688482,MCT,1.26953e-07,1.04525e-05,1,1
AACT2,FPPS2,0.731948,MPDC1,0.00233029,0.0397902,1,0.997572
AACT2,HMGR2,0.712897,MK,4.65968e-06,0.000203107,1,0.999995
AACT2,IPPI1,0.641348,MPDC1,8.58695e-05,0.00227247,1,0.99986
```

## 6. Your own data

- **Input:** a CSV with one column per gene and one row per observation (an array, a sample). The first row holds the gene names. A first column of sample names is skipped. Use at least a few dozen observations.
- **`--log` / `log=True`:** take the logarithm first. Use it for raw intensities, not for values that are already logarithms or log ratios.
- **`--alpha`, `--adjust`:** the level of the edge test (0.05) and the adjustment over all pairs (`fdr`, `bonferroni`, `holm` or `none`).
- **Output:** one row per pair with `correlation`, `explained_by` (the third gene with the largest p-value), `p_max` (that p-value), `p_adjusted`, `edge` (1 or 0) and `theta`.

```bash
ggm3 my_expression.csv --log -o pairs.csv
```

To see which genes outside the network explain an edge, give them as candidates. θ of a pair falls when a candidate explains its correlation, and `well_attaching` lists those candidates:

```python
theta_after = ggm3.latent_graph(x, candidates=c)["theta"]        # c: observations by candidate genes
lists = ggm3.well_attaching(x, c, pairs=[(0, 1), (0, 2)])         # candidate indices for each pair
```

The conventional graphical Gaussian model of the paper is `ggm3.backward_selection(covariance, n)`.

To see the method on all of the paper's results, with the comparison against the published figures, open the reproduction: <https://github.com/jeonglab-bcm/fossil/tree/main/PMC545783>.
