"""The four steps of the method as one call."""

from __future__ import annotations

import numpy as np

from . import core as C


def constant_genes(expression: dict, fraction: float = 0.2) -> list[str]:
    """The genes whose profile varies least: the lowest `fraction` by standard deviation over time."""
    names = list(expression)
    sd = np.array([np.std(np.asarray(expression[g], dtype=float)) for g in names])
    cut = np.quantile(sd, fraction)
    return [g for g, s in zip(names, sd) if s <= cut]


def find_regulation(sequences: dict, chip: dict, gene_sets: dict, background, expression: dict | None = None, *,
                    target_p: float = 1e-2, non_target_p: float = 0.8, min_targets: int = 10,
                    motif_p: float = 1e-8, top: int = 10, min_sequences: int = 26, min_occurrences: int = 10,
                    combination_p: float = 2e-5, min_promoters: int = 8, max_order: int = 3,
                    tf_p: float = 1e-2) -> dict:
    """Run the method of Kato et al. 2004.

    sequences   {gene: upstream sequence}; these genes are the whole set of promoters
    chip        {TF: {gene: p-value of binding}}
    gene_sets   {name: genes}, the foreground sets (the paper: the genes of each cell-cycle phase)
    background  the genes of the background of step 2 (the paper: non-cell-cycle genes with a constant profile)
    expression  {gene: profile over time}; without it the coherence step is skipped

    Step 1 looks, for each TF and each gene set (and the union of the sets, "All"), for the words
    over-represented in the TF's targets of the set (binding p < `target_p`) against its non-targets
    (p > `non_target_p`) outside every set. Step 2 looks in each gene set for combinations of up to
    `max_order` of those motifs. Step 3 keeps the combinations whose genes have a more coherent expression
    than the gene set as a whole. Step 4 lists the TFs bound to a significant share of the promoters with
    each combination.

    Returns {"motifs": [...], "combinations": [...]}: one row for each motif of a TF and a set, and one for each
    kept combination with its counts, p-value, ASD score, genes and over-represented TFs.
    """
    P = C.Promoters(sequences)
    universe = list(sequences)
    union = sorted({g for genes in gene_sets.values() for g in genes if g in P.index})
    in_union = set(union)
    outside = [g for g in universe if g not in in_union]
    sets = dict({"All": union}, **{k: [g for g in v if g in P.index] for k, v in gene_sets.items()})

    motifs, pool = [], {}
    for tf, pv in chip.items():
        targets = {g for g in universe if pv.get(g, 1.0) < target_p}
        non = [g for g in outside if pv.get(g, 0.0) > non_target_p]
        if not non:
            continue
        for name, genes in sets.items():
            fg = [g for g in genes if g in targets]
            if len(fg) < min_targets:
                continue
            for m in C.single_motifs(P, fg, non, union, p_threshold=motif_p, top=top,
                                     min_sequences=min_sequences, min_occurrences=min_occurrences):
                motifs.append(dict({"tf": tf, "set": name}, **m))
                pool.setdefault(m["motif"], set()).add(tf)

    bound = {tf: {g for g in universe if pv.get(g, 1.0) < target_p} for tf, pv in chip.items()}
    profiles = None
    if expression is not None:
        profiles = {g: np.asarray(v, dtype=float) for g, v in expression.items()}

    def score(genes):
        rows = [profiles[g] for g in genes if g in profiles]
        if len(rows) < 2:
            return None
        return C.asd_score(C.normalize_profiles(np.array(rows)))

    combos = []
    for name, genes in gene_sets.items():
        genes = [g for g in genes if g in P.index]
        whole = score(genes) if profiles is not None else None
        for c in C.combinations(P, sorted(pool), genes, background, max_order=max_order,
                                p_threshold=combination_p, min_promoters=min_promoters):
            with_c = C.genes_with(P, c["motifs"], genes)
            row = dict({"set": name}, **c)
            row["genes"] = with_c
            if profiles is not None:
                row["asd"] = score(with_c)
                row["asd_of_set"] = whole
                if row["asd"] is None or whole is None or row["asd"] >= whole:
                    continue
            row["tfs"] = C.overrepresented_tfs(bound, universe, with_c, tf_p)
            row["chip_tfs"] = {m: sorted(pool[m]) for m in c["motifs"]}
            combos.append(row)
    return {"motifs": motifs, "combinations": combos}
