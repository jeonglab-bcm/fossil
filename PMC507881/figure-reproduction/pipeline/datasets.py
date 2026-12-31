"""Read the inputs of the PMC507881 reproduction from a downloads folder (fetch_inputs.sh).

- gene sets: the paper's own lists, from the 2004 Wayback captures of its supplementary website
  (4,339 non-redundant promoters; 563 cell-cycle genes in five phases; 3,776 other genes), kept as
  published/gene_sets.json;
- ChIP p-values: Lee et al. 2002, binding_by_gene.tsv (113 regulators);
- upstream sequences: cut from an SGD genome release (chromosomes and ORF coordinates);
- expression: Cho et al. 1998, the 17-point cdc28 time course as shipped in the CRAN package som.
"""
import bz2
import re
import tarfile
from pathlib import Path

import numpy as np

PHASES = ["G1", "S", "SG2", "G2M", "MG1"]
PHASE_FILE = {"All": "cc", "G1": "g1", "S": "s", "SG2": "sg2", "G2M": "g2m", "MG1": "mg1", "NCC": "ncc", "ALL4339": "all"}
PHASE_LABEL = {"All": "All", "G1": "G1", "S": "S", "SG2": "S/G2", "G2M": "G2/M", "MG1": "M/G1"}
ORF_RE = re.compile(r"\b(Y[A-P][LR]\d{3}[WCwc](?:-[A-Za-z])?)\b")
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10, "XI": 11,
         "XII": 12, "XIII": 13, "XIV": 14, "XV": 15, "XVI": 16, "Mito": 17}
_COMP = str.maketrans("ACGTacgt", "TGCATGCA")


def html_text(path):
    """Text of an archived page (Shift_JIS, as its header says), tags removed, table cells as tabs."""
    import html
    h = Path(path).read_bytes().decode("shift_jis", errors="replace")
    h = re.sub(r"(?is)<(script|style).*?</\1>", "", h)
    h = re.sub(r"(?i)</(td|th)>", "\t", h)
    h = re.sub(r"(?i)<(br|/p|/tr|/h\d|/li)[^>]*>", "\n", h)
    return html.unescape(re.sub(r"<[^>]+>", "", h))


def gene_sets(published):
    """The paper's gene lists, as extracted from its website into published/gene_sets.json:
    {'ALL4339', 'All' (cell cycle), 'G1', 'S', 'SG2', 'G2M', 'MG1', 'NCC'} -> list of ORF names."""
    import json
    return json.load(open(Path(published) / "gene_sets.json"))


def chip_pvalues(downloads):
    """Lee et al. 2002: (regulators, {gene: array of p-values, nan where blank})."""
    rows = [l.rstrip("\r\n").split("\t") for l in open(Path(downloads) / "binding_by_gene.tsv", errors="replace")]
    cols = [(i, n) for i, n in enumerate(rows[1]) if n.strip()]
    tfs = [n.strip() for _, n in cols]
    out = {}
    for r in rows[2:]:
        vals = []
        for i, _ in cols:
            try:
                vals.append(float(r[i]))
            except (IndexError, ValueError):
                vals.append(float("nan"))
        out[r[0].upper()] = np.array(vals)
    return tfs, out


def bound_sets(tfs, pvals, genes, below=1e-2):
    """{TF: set of the genes given with ChIP p-value < below}."""
    return {tf: {g for g in genes if g in pvals and pvals[g][j] < below} for j, tf in enumerate(tfs)}


def _read_fasta(fh):
    name, buf = None, []
    for line in fh:
        line = line.decode("latin1") if isinstance(line, bytes) else line
        if line.startswith(">"):
            if name is not None:
                yield name, "".join(buf)
            name, buf = line[1:].strip(), []
        else:
            buf.append(line.strip())
    if name is not None:
        yield name, "".join(buf)


# ">ORFN:YAL001C TFC3, Chr I from 147591-147660,147751-151163, reverse complement" (June 2001), and with
# "SGDID:..." after the gene name and ", intron sequence removed" at the end (October 2003): the name, the
# chromosome, every interval of the coding sequence, then comma-separated remarks.
_ORF_HEAD = re.compile(r"ORFN:(\S+)\s.*?,\s*Chr (\S+) from (\d+-\d+(?:,\d+-\d+)*)((?:,\s*[A-Za-z][^,]*)*)\s*$")


def parse_orf_header(head):
    """(name, chromosome number, intervals [(a, b), ...] as listed, strand) from a header of SGD's orf_coding
    file. An ORF with introns lists one interval for each exon; the strand is "-" when a remark after the
    intervals says "reverse complement". Raises ValueError for a header that does not have this form."""
    mm = _ORF_HEAD.match(head.strip())
    if not mm or mm.group(2) not in ROMAN:
        raise ValueError(f"ORF header not understood: {head!r}")
    intervals = [tuple(int(x) for x in part.split("-")) for part in mm.group(3).split(",")]
    remarks = [r.strip() for r in mm.group(4).split(",") if r.strip()]
    return mm.group(1).upper(), ROMAN[mm.group(2)], intervals, "-" if "reverse complement" in remarks else "+"


def genome(downloads, release="R20-1-1_20010629"):
    """(chromosomes {number: sequence}, ORFs {name: (chromosome, start, end, strand)}) of an SGD release.
    start < end are the outer coordinates of the coding sequence (introns inside)."""
    tgz = Path(downloads) / f"S288C_reference_genome_{release}.tgz"
    chroms, orfs = {}, {}
    with tarfile.open(tgz) as tar:
        for m in tar.getmembers():
            base = Path(m.name).name
            if base.startswith("._") or not m.isfile():
                continue
            if base.startswith("S288C_reference_sequence"):
                for i, (_, seq) in enumerate(_read_fasta(tar.extractfile(m)), 1):
                    chroms[i] = seq.upper()
            elif base.startswith("orf_coding"):
                for head, _ in _read_fasta(tar.extractfile(m)):
                    name, chrom, intervals, strand = parse_orf_header(head)
                    nums = [x for iv in intervals for x in iv]
                    orfs[name] = (chrom, min(nums), max(nums), strand)
    return chroms, orfs


def upstream_sequences(chroms, orfs, genes, length=600, clip=True, clip_by=None):
    """The `length` bases upstream of each gene's start codon, read on the gene's strand. With `clip`, the
    sequence stops at the nearest coding sequence upstream (RSA-tools' "without overlapping to coding
    sequences"); a gene whose start lies inside another ORF then gets an empty sequence. `clip_by` limits
    the ORFs that stop a sequence to the names given."""
    by_chr = {}
    for name, (c, s, e, _) in orfs.items():
        if clip_by is None or name in clip_by:
            by_chr.setdefault(c, []).append((s, e, name))
    out = {}
    for g in genes:
        if g not in orfs:
            out[g] = ""
            continue
        c, s, e, strand = orfs[g]
        seq = chroms[c]
        if strand == "+":
            lo, hi = max(1, s - length), s - 1  # 1-based inclusive
            if clip:
                for s2, e2, n2 in by_chr.get(c, ()):
                    if n2 != g and s2 <= hi and e2 >= lo:
                        lo = max(lo, e2 + 1)
            out[g] = seq[lo - 1:hi] if hi >= lo else ""
        else:
            lo, hi = e + 1, min(len(seq), e + length)
            if clip:
                for s2, e2, n2 in by_chr.get(c, ()):
                    if n2 != g and s2 <= hi and e2 >= lo:
                        hi = min(hi, s2 - 1)
            out[g] = seq[lo - 1:hi].translate(_COMP)[::-1] if hi >= lo else ""
    return out


def cho_expression(downloads):
    """Cho et al. 1998, cdc28-13 time course: ({ORF: 17 values at 0..160 min}, times). Probe names are upper-cased;
    when an ORF has several probes the first is kept."""
    with tarfile.open(next(Path(downloads).glob("som_*.tar.gz"))) as tar:
        raw = bz2.decompress(tar.extractfile("som/data/yeast.tab.bz2").read()).decode()
    lines = raw.strip().splitlines()
    out = {}
    for l in lines[1:]:
        f = l.split()
        name = f[0].strip('"').split("/")[0].upper()  # probes are named ORF/GENE
        if ORF_RE.fullmatch(name) and name not in out:
            out[name] = np.array([float(x) for x in f[1:18]])
    return out, list(range(0, 170, 10))
