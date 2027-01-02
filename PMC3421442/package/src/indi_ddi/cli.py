"""Command line: indi-ddi features | score.

indi-ddi features --known K.tsv --similarity NAME=FILE [--similarity NAME=FILE ...] --pairs PAIRS.csv [-o OUT.csv]
indi-ddi score    --known K.tsv --similarity NAME=FILE [--similarity NAME=FILE ...] [--seed N] [-o OUT.csv]
"""

from __future__ import annotations

import argparse
import csv
import sys

import numpy as np

from . import __version__, example_path, feature_names, pair_features, read_matrix, read_pairs, score_all_pairs, write_scores


def _similarities(specs):
    names, mats = [], []
    for spec in specs:
        if "=" not in spec:
            raise SystemExit(f"--similarity takes NAME=FILE, got {spec!r}")
        name, path = spec.split("=", 1)
        names.append(name)
        mats.append(read_matrix(path))
    return names, mats


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="indi-ddi",
        description="INDI (Gottlieb et al. 2012): score drug pairs by their similarity to known drug-drug interactions.",
    )
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    ap.add_argument("--example-path", action="store_true", help="print the folder of the bundled example files and exit")
    sub = ap.add_subparsers(dest="command")
    for name, text in (("features", "the INDI features of the given drug pairs"),
                       ("score", "train on the known interactions and score every other drug pair")):
        p = sub.add_parser(name, help=text, description=text)
        p.add_argument("--known", required=True, help="square 0/1 matrix of known interactions (tab-separated, no header)")
        p.add_argument("--similarity", action="append", required=True, metavar="NAME=FILE",
                       help="a drug-drug similarity matrix over the same drugs; give at least one")
        p.add_argument("-o", "--output", help="output CSV (default: standard output)")
        if name == "features":
            p.add_argument("--pairs", required=True, help="CSV with columns drug1 and drug2 (0-based row numbers)")
        else:
            p.add_argument("--seed", type=int, default=0, help="seed of the random negative sets (default 0)")
    args = ap.parse_args(argv)
    if args.example_path:
        print(example_path().parent)
        return 0
    if not args.command:
        ap.error("give a command: features or score")
    names, sims = _similarities(args.similarity)
    known = read_matrix(args.known)
    out = open(args.output, "w", newline="", encoding="utf-8") if args.output else sys.stdout
    try:
        if args.command == "features":
            pairs = read_pairs(args.pairs)
            feats = pair_features(sims, known, pairs)
            w = csv.writer(out, lineterminator="\n")
            w.writerow(["drug1", "drug2"] + feature_names(names))
            for (a, b), row in zip(pairs, feats):
                w.writerow([int(a), int(b)] + [f"{v:.9f}" for v in row])
        else:
            r = score_all_pairs(sims, known, np.random.default_rng(args.seed))
            order = np.argsort(-r["scores"], kind="stable")
            write_scores(r["pairs"][order], r["scores"][order], out)
    finally:
        if args.output:
            out.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
