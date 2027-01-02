"""Read expression tables, run both modified GGM approaches, and write the table of gene pairs."""

from __future__ import annotations

import csv

import numpy as np

from .core import frequentist_graph, latent_graph

COLUMNS = ("gene_a", "gene_b", "correlation", "explained_by", "p_max", "p_adjusted", "edge", "theta")


def read_expression(path, log=False):
    """Read a CSV with one column per gene and one row per observation.

    The first row holds the gene names. A first column that is not numeric (sample names) is
    skipped. ``log`` takes the natural logarithm of the values, which the paper does before any
    model is fitted. Returns ``(names, x)`` with x an n by q array.
    """
    with open(path, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.reader(f) if r and any(c.strip() for c in r)]
    if len(rows) < 2:
        raise ValueError(f"{path}: a header row and at least one row of values are needed")
    header, body = rows[0], rows[1:]
    if any(len(r) != len(header) for r in body):
        raise ValueError(f"{path}: every row must have {len(header)} columns")

    def numeric(v):
        try:
            float(v)
        except ValueError:
            return False
        return True

    first = 0 if all(numeric(r[0]) for r in body) else 1
    names = [h.strip() for h in header[first:]]
    if len(set(names)) != len(names):
        raise ValueError(f"{path}: gene names must be unique")
    try:
        x = np.array([[float(v) for v in r[first:]] for r in body])
    except ValueError as err:
        raise ValueError(f"{path}: a value is not a number ({err})") from None
    if log:
        if (x <= 0).any():
            raise ValueError(f"{path}: the logarithm needs positive values")
        x = np.log(x)
    return names, x


def pair_table(names, x, alpha=0.05, adjust="fdr", candidates=None):
    """Both modified GGM approaches for every pair of genes, as a list of dict rows.

    Each row has the keys of ``COLUMNS``: the pair, its Pearson correlation, the third gene that
    explains it best (the k with the largest p-value of rho_ij|k = 0), that p-value, its adjusted
    value, whether the frequentist approach draws the edge (1 or 0), and theta of the latent
    random graph approach. ``candidates`` (n by m) are extra genes that enter theta as the paper's
    second level describes.
    """
    if len(names) != np.shape(x)[1]:
        raise ValueError("one name per column of x is needed")
    fr = frequentist_graph(x, alpha=alpha, adjust=adjust)
    lat = latent_graph(x, candidates=candidates)
    rows = []
    q = len(names)
    for i in range(q):
        for j in range(i + 1, q):
            rows.append({
                "gene_a": names[i],
                "gene_b": names[j],
                "correlation": float(fr["correlation"][i, j]),
                "explained_by": names[int(fr["explained_by"][i, j])],
                "p_max": float(fr["p_max"][i, j]),
                "p_adjusted": float(fr["p_adjusted"][i, j]),
                "edge": int(fr["adjacency"][i, j]),
                "theta": float(lat["theta"][i, j]),
            })
    return rows


def write_table(rows, f):
    """Write the rows of ``pair_table`` as CSV to an open text file."""
    w = csv.writer(f, lineterminator="\n")
    w.writerow(COLUMNS)
    for r in rows:
        w.writerow([r["gene_a"], r["gene_b"], f"{r['correlation']:.6f}", r["explained_by"],
                    f"{r['p_max']:.6g}", f"{r['p_adjusted']:.6g}", r["edge"], f"{r['theta']:.6g}"])


def read_table(path):
    """Read a CSV written by ``write_table`` back into rows with numbers."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("correlation", "p_max", "p_adjusted", "theta"):
            r[k] = float(r[k])
        r["edge"] = int(r["edge"])
    return rows


def read_edges(path):
    """Read a CSV of expected edges (columns ``a`` and ``b``, other columns kept) as a list of
    dict rows."""
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
