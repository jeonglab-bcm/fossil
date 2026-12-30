"""Networks with BioGRID's genetic interactions added (a reviewer's hypothesis, PR #65).

The paper says only that its interactions came from "BioGrid". BioGRID also holds genetic interactions,
and many Tong 2004 SGI pairs are reported again there by other papers, so those labels become edges.

  genetic_other                 our network plus the genetic interactions of papers other than Tong 2004
  genetic_other_no_tong_pairs   the same with every Tong SGI pair removed from the added edges
  genetic_all                   our network plus every genetic interaction, Tong 2004 included

Genes that only the added edges name get a row of condition means (as genes without expression do in
the paper), appended after genes.txt so every existing index keeps its meaning.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

VARIANTS = ("genetic_other", "genetic_other_no_tong_pairs", "genetic_all")


def added_edges(inputs, variant):
    ind = Path(inputs)
    if variant not in VARIANTS:
        raise KeyError(variant)
    add = [tuple(l.split("\t")) for l in (ind / "genetic_other.tsv").read_text().splitlines() if l]
    if variant == "genetic_all":
        add += [tuple(l.split("\t")) for l in (ind / "sgi_pairs.tsv").read_text().splitlines() if l]
    if variant == "genetic_other_no_tong_pairs":
        tong = {frozenset(l.split("\t")) for l in (ind / "sgi_pairs.tsv").read_text().splitlines() if l}
        add = [e for e in add if frozenset(e) not in tong]
    return add


def extend(genes, X, E, inputs, variant):
    """(genes, X, E, added) with the variant's edges added; genes and X are extended as needed."""
    genes = list(genes)
    idx = {g: i for i, g in enumerate(genes)}
    n = len(genes)
    add = added_edges(inputs, variant)
    for a, b in add:
        for g in (a, b):
            if g not in idx:
                idx[g] = len(genes)
                genes.append(g)
    Xe = np.vstack([X, np.repeat(X.mean(0, keepdims=True), len(genes) - n, axis=0)])
    Ee = np.unique(np.sort(np.vstack([E, np.array([(idx[a], idx[b]) for a, b in add if a != b])]), axis=1), axis=0)
    return genes, Xe, Ee, {frozenset(e) for e in add}
