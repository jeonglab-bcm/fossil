"""Read and write the plain files the command line and the tutorial use."""

from __future__ import annotations

import csv
from pathlib import Path


def read_fasta(path) -> dict[str, str]:
    """FASTA file -> {name: sequence}. The name is the header up to the first blank."""
    seqs: dict[str, list[str]] = {}
    name = None
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line.startswith(">"):
                name = line[1:].split()[0] if line[1:].split() else ""
                if not name:
                    raise ValueError(f"{path}: a FASTA header has no name")
                if name in seqs:
                    raise ValueError(f"{path}: sequence {name!r} appears twice")
                seqs[name] = []
            elif line:
                if name is None:
                    raise ValueError(f"{path}: sequence data before the first header")
                seqs[name].append(line)
    if not seqs:
        raise ValueError(f"{path}: no sequences")
    return {k: "".join(v).upper() for k, v in seqs.items()}


def read_gene_list(path) -> list[str]:
    """One gene name per line; blank lines and lines starting with # are skipped."""
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#"):
                out.append(line.split()[0])
    return out


def read_table(path) -> list[dict]:
    """CSV with a header row -> list of rows; numbers are converted."""
    def conv(x):
        try:
            return int(x)
        except ValueError:
            try:
                return float(x)
            except ValueError:
                return x
    with open(path, newline="", encoding="utf-8") as fh:
        return [{k: conv(v) for k, v in row.items()} for row in csv.DictReader(fh)]


def write_table(rows: list[dict], fh, columns=None) -> None:
    """Rows -> CSV on an open file. Lists and tuples are joined with '+'."""
    columns = columns or (list(rows[0]) if rows else [])
    w = csv.writer(fh, lineterminator="\n")
    w.writerow(columns)
    for r in rows:
        w.writerow(["+".join(map(str, r[c])) if isinstance(r.get(c), (list, tuple)) else
                    (repr(r[c]) if isinstance(r.get(c), float) else r.get(c, "")) for c in columns])


def _matrix(path) -> tuple[list[str], dict[str, list[float]]]:
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    if not rows or len(rows[0]) < 2:
        raise ValueError(f"{path}: need a header row and at least two columns")
    return rows[0][1:], {r[0]: [float(x) for x in r[1:]] for r in rows[1:] if r}


def read_chip(path) -> dict[str, dict[str, float]]:
    """CSV with a column of genes and one column of binding p-values per factor -> {factor: {gene: p}}."""
    tfs, rows = _matrix(path)
    return {tf: {g: v[j] for g, v in rows.items()} for j, tf in enumerate(tfs)}


def read_expression(path) -> dict[str, list[float]]:
    """CSV with a column of genes and one column per time point -> {gene: profile}."""
    return _matrix(path)[1]


def read_gene_sets(path) -> dict[str, list[str]]:
    """CSV with the columns gene and set -> {set: genes}."""
    out: dict[str, list[str]] = {}
    for r in read_table(path):
        out.setdefault(str(r["set"]), []).append(str(r["gene"]))
    return out
