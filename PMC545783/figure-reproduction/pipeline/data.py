"""Read the paper's expression files (Additional data files 1 and 2) and the galactose data."""

from __future__ import annotations

import numpy as np

# Table 1 of the paper: name, AGI number, subcellular location
TABLE1 = """AACT1 At5g47720 C|AACT2 At5g48230 C|CMK At2g26930 P|DPPS1 At2g23410 C/ER|DPPS2 At5g58770 M|
DPPS3 At5g58780 ER|DXPS1 At3g21500 P|DXPS2 At4g15560 P*|DXPS3 At5g11380 P|DXR At5g62790 P*|
FPPS1 At4g17190 C|FPPS2 At5g47770 C/M*|GGPPS1 At1g49530 M*|GGPPS2 At2g18620 P|GGPPS3 At2g18640 C/ER*|
GGPPS4 At2g23800 C/ER*|GGPPS5 At3g14510 M|GGPPS6 At3g14530 P|GGPPS7 At3g14550 P*|GGPPS8 At3g20160 C/ER|
GGPPS9 At3g29430 M|GGPPS10 At3g32040 P|GGPPS11 At4g36810 P*|GGPPS12 At4g38460 P|GPPS At2g34630 P*|
HDR At4g34350 P|HDS At5g60600 P*|HMGR1 At1g76490 C/ER*|HMGR2 At2g17370 C/ER*|HMGS At4g11820 C|
IPPI1 At3g02780 P|IPPI2 At5g16440 C|MCT At2g02500 P*|MECPS At1g63970 P|MK At5g27450 C|
MPDC1 At2g38700 C|MPDC2 At3g54250 C|PPDS1 At1g17050 P|PPDS2 At1g78510 P|UPPS1 At2g17570 M"""
TABLE1 = [tuple(r.split()) for r in TABLE1.replace("\n", "").split("|")]
# names as the supplement writes them -> names of Table 1
RENAME = {"DXPS2(cla1)": "DXPS2", "GGPPS1mt": "GGPPS1", "PPDS2mt": "PPDS2"}


def _rows(path, n_meta):
    rows = [line.split() for line in open(path, errors="replace").read().split("\n")]
    rows = [r for r in rows if len(r) == n_meta + 118]
    header, rows = rows[0], rows[1:]
    assert header[n_meta] == "c1" and header[-1] == "c118", header[:8]
    meta = [r[:n_meta] for r in rows]
    values = np.array([[float(v) for v in r[n_meta:]] for r in rows])
    return meta, values


def load_isoprenoid(path):
    """Additional data file 1: 39 genes by 118 arrays. Returns names, AGI numbers, pathway
    ('MVA' or 'MEP', as the file labels them) and the log expression, arrays in rows."""
    meta, values = _rows(path, 6)
    names = [RENAME.get(m[3], m[3]) for m in meta]
    agi = [m[2] for m in meta]
    pathway = ["MEP" if m[0].startswith("Non-") else "MVA" for m in meta]
    return names, agi, pathway, np.log(values).T


def load_candidates(path):
    """Additional data file 2: 795 genes of 56 other pathways. Returns pathway name, probe set,
    AGI number and the log expression, arrays in rows."""
    meta, values = _rows(path, 4)
    return [m[0] for m in meta], [m[2] for m in meta], [m[3] for m in meta], np.log(values).T


GAL_GENES = {"YBR020W": "GAL1", "YLR081W": "GAL2", "YDR009W": "GAL3", "YPL248C": "GAL4",
             "YMR105C": "GAL5", "YNL239W": "GAL6", "YBR018C": "GAL7", "YBR019C": "GAL10",
             "YML051W": "GAL80"}


def load_galactose(path):
    """Ideker et al. 2001: log10 expression ratios of 5,934 genes in 20 perturbations and the
    significance (lambda) of each. Returns ORF ids, common names, ratios (experiments in rows) and
    lambda (genes in rows)."""
    orfs, names, ratios, lam = [], [], [], []
    with open(path) as f:
        next(f)
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 42 or p[0].startswith("NumSigGenes"):
                continue
            orfs.append(p[0])
            names.append(p[1])
            ratios.append([float(v) for v in p[2:22]])
            lam.append([float(v) for v in p[22:42]])
    return orfs, names, np.array(ratios).T, np.array(lam)
