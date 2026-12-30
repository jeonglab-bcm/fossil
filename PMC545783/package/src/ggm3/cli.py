"""Command line: ggm3 INPUT.csv [-o OUTPUT.csv] [--log] [--alpha A] [--adjust METHOD]."""

from __future__ import annotations

import argparse
import sys

from . import __version__, example_path, pair_table, read_expression, write_table


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="ggm3",
        description="Sparse graphical Gaussian modelling with three-gene subnetworks (Wille et al. "
                    "2004): for every pair of genes, the frequentist edge and theta of the latent "
                    "random graph.",
    )
    ap.add_argument("input", nargs="?", help="CSV with one column per gene and one row per observation")
    ap.add_argument("-o", "--output", help="output CSV (default: standard output)")
    ap.add_argument("--log", action="store_true", help="take the natural logarithm of the values first")
    ap.add_argument("--alpha", type=float, default=0.05, help="level of the edge test (default: 0.05)")
    ap.add_argument("--adjust", choices=("fdr", "bonferroni", "holm", "none"), default="fdr",
                    help="adjustment of the p-values over all pairs (default: fdr)")
    ap.add_argument("--edges-only", action="store_true", help="write only the pairs with an edge")
    ap.add_argument("--example-path", action="store_true",
                    help="print the path of the bundled example input and exit")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = ap.parse_args(argv)

    if args.example_path:
        print(example_path())
        return 0
    if not args.input:
        ap.error("INPUT is required")
    if not 0 < args.alpha < 1:
        ap.error("--alpha must lie between 0 and 1")
    try:
        names, x = read_expression(args.input, log=args.log)
        rows = pair_table(names, x, alpha=args.alpha, adjust=args.adjust)
    except (OSError, ValueError) as err:
        print(f"ggm3: {err}", file=sys.stderr)
        return 2
    if args.edges_only:
        rows = [r for r in rows if r["edge"]]
    if args.output:
        with open(args.output, "w", newline="", encoding="utf-8") as f:
            write_table(rows, f)
    else:
        write_table(rows, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
