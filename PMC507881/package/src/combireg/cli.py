"""Command line: combireg motifs ... | combireg run ..."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__, core, example_path
from .api import find_regulation
from .io import read_chip, read_expression, read_fasta, read_gene_list, read_gene_sets, write_table

MOTIF_COLUMNS = ["motif", "a", "b", "c", "d", "chi2", "p", "rank"]


def _out(rows, columns, path):
    if path:
        with open(path, "w", newline="", encoding="utf-8") as fh:
            write_table(rows, fh, columns)
    else:
        write_table(rows, sys.stdout, columns)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="combireg",
        description="Over-represented motifs, motif combinations and the transcription factors behind them "
                    "(Kato et al., Genome Biology 5:R56, 2004).")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    ap.add_argument("--example-path", action="store_true", help="print the folder of the bundled example data and exit")
    sub = ap.add_subparsers(dest="command")

    m = sub.add_parser("motifs", help="step 1 alone: the words over-represented in one set of promoters against another")
    m.add_argument("promoters", help="FASTA file of upstream sequences")
    m.add_argument("--foreground", required=True, help="file with one gene per line")
    m.add_argument("--background", required=True, help="file with one gene per line")
    m.add_argument("--p", type=float, default=1e-8, help="p-value threshold (default 1e-8)")
    m.add_argument("--top", type=int, default=10, help="how many motifs to keep before merging (default 10)")
    m.add_argument("--min-occurrences", type=int, default=10, help="occurrences needed in the foreground (default 10)")
    m.add_argument("-o", "--output", help="output CSV (default: standard output)")

    r = sub.add_parser("run", help="all four steps: motifs per factor, combinations per gene set, coherence, factors")
    r.add_argument("promoters", help="FASTA file of upstream sequences; its genes are the whole set of promoters")
    r.add_argument("--chip", required=True, help="CSV: gene, then one column of binding p-values per factor")
    r.add_argument("--gene-sets", required=True, help="CSV with the columns gene and set")
    r.add_argument("--background", required=True, help="file with one gene per line: the background of the combination step")
    r.add_argument("--expression", help="CSV: gene, then one column per time point; without it coherence is not checked")
    r.add_argument("--min-sequences", type=int, default=26, help="promoters of the gene sets that must hold a motif (default 26)")
    r.add_argument("--combination-p", type=float, default=2e-5, help="p-value threshold of a combination (default 2e-5)")
    r.add_argument("--min-promoters", type=int, default=8, help="promoters of the set that must hold a combination (default 8)")
    r.add_argument("--tf-p", type=float, default=1e-2, help="p-value threshold of an over-represented factor (default 1e-2)")
    r.add_argument("-o", "--outdir", default=".", help="folder for motifs.csv and combinations.csv (default: here)")
    args = ap.parse_args(argv)

    if args.example_path:
        print(example_path().parent)
        return 0
    if args.command == "motifs":
        P = core.Promoters(read_fasta(args.promoters))
        rows = core.single_motifs(P, read_gene_list(args.foreground), read_gene_list(args.background),
                                  p_threshold=args.p, top=args.top, min_occurrences=args.min_occurrences)
        _out(rows, MOTIF_COLUMNS, args.output)
        return 0
    if args.command == "run":
        res = find_regulation(read_fasta(args.promoters), read_chip(args.chip), read_gene_sets(args.gene_sets),
                              read_gene_list(args.background),
                              read_expression(args.expression) if args.expression else None,
                              min_sequences=args.min_sequences, combination_p=args.combination_p,
                              min_promoters=args.min_promoters, tf_p=args.tf_p)
        out = Path(args.outdir)
        out.mkdir(parents=True, exist_ok=True)
        _out(res["motifs"], ["tf", "set"] + MOTIF_COLUMNS, out / "motifs.csv")
        rows = [dict(c, n_genes=len(c["genes"]), tfs=[t["tf"] for t in c["tfs"]]) for c in res["combinations"]]
        cols = ["set", "motifs", "a", "b", "c", "d", "chi2", "p", "n_genes", "tfs"]
        if args.expression:
            cols[8:8] = ["asd", "asd_of_set"]
        _out(rows, cols, out / "combinations.csv")
        print(f"{len(res['motifs'])} motifs, {len(res['combinations'])} combinations written to {out}", file=sys.stderr)
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
