# ggm3

Sparse graphical Gaussian modelling with three-gene subnetworks. For every pair of genes the package asks whether a third gene explains their correlation, and gives the two answers of the paper: an edge (the frequentist approach) and an edge probability θ (the latent random graph approach). It also has the conventional method the paper compares with, stepwise backward selection in a graphical Gaussian model.

The method comes from:

> Wille A, Zimmermann P, Vranová E, Fürholz A, Laule O, Bleuler S, Hennig L, Prelić A, von Rohr P, Thiele L, Zitzler E, Gruissem W, Bühlmann P. Sparse graphical Gaussian modeling of the isoprenoid gene network in *Arabidopsis thaliana*. *Genome Biology* 5:R92 (2004). doi:10.1186/gb-2004-5-11-r92

The authors' code was never released, so everything here is written from the paper's text. The paper fitted the conventional model with MIM 3.1, a Windows program that is not the authors' and is not open; `backward_selection` is our own version of that step, checked against the paper and not against MIM. The package is in Python: the method needs only linear algebra and a chi-squared distribution, and no R or Bioconductor package.

Its reproduction (pipeline, results and comparison with the published figures) is at <https://github.com/jeonglab-bcm/fossil/tree/main/PMC545783>.

## Install

```bash
pip install "git+https://github.com/jeonglab-bcm/fossil#subdirectory=PMC545783/package"
```

Python 3.10 or later, with NumPy and SciPy. The extra `fast` (`ggm3[fast]`) adds Numba, which compiles the model fits of backward selection; the results are the same without it.

Or with uv:

```bash
uv pip install "git+https://github.com/jeonglab-bcm/fossil#subdirectory=PMC545783/package"
```

## Use

```python
import ggm3

names, x = ggm3.read_expression(ggm3.example_path(), log=True)   # the bundled example input
graph = ggm3.frequentist_graph(x, alpha=0.05)                    # edges
theta = ggm3.latent_graph(x)["theta"]                            # edge probabilities
print(int(graph["adjacency"].sum() // 2), "edges")
```

From the command line:

```bash
ggm3 "$(ggm3 --example-path)" --log -o pairs.csv
```

The [tutorial](tutorial/TUTORIAL.md) installs the package, runs it on the bundled example input, compares the result with the edges of the paper's Figure 3, and explains the input and output formats.

## Functions

| Function | What it does |
| --- | --- |
| `frequentist_graph(x, alpha, adjust)` | For each pair, the largest p-value of ρ(i,j given k) = 0 over all third genes k, adjusted over all pairs; an edge when it is below `alpha`. |
| `latent_graph(x, candidates, theta_candidates)` | θ of every pair by the iteration of the paper's Equation 5. Candidate genes outside the network enter with a fixed θ. |
| `well_attaching(x, candidates, pairs)` | The candidate genes that explain the correlation of each pair. |
| `backward_selection(s, n, criterion)` | The conventional model: stepwise backward edge removal under BIC, AIC or a test. `newton=True` makes the same search much faster when genes are nearly collinear. |
| `bootstrap_backward_selection(x, n_boot, seed)` | The share of bootstrap samples in which backward selection keeps each edge. |
| `pair_table`, `read_expression`, `write_table`, `read_table` | The table of all pairs, and the CSV helpers the command line uses. |

## Input and output

- Input: CSV with one column per gene and one row per observation. The first row holds the gene names. A first column of sample names is skipped.
- Output: CSV with one row per pair of genes: `gene_a`, `gene_b`, `correlation`, `explained_by` (the third gene with the largest p-value), `p_max`, `p_adjusted`, `edge` (1 or 0) and `theta`.

## Licence

MIT. See [LICENSE](LICENSE). The example data are from the paper's Additional data file 1 (CC BY 2.0) and are described in [data/README.md](src/ggm3/data/README.md).
