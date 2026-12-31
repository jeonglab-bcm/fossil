"""Shared by the pipeline scripts: the supplement's file names, the order of the seven measures, seeds."""
import json
import os

import numpy as np

# The paper's order (Materials and methods, "Similarity measures"), with the letters of Fig. S6.
MEASURES = [
    ("chemical", "chemicalSimilarityMat", "A", "Chemical"),
    ("ligand", "ligandSimilarityMat", "B", "Ligand chemical similarity"),
    ("side_effect", "SideEffectSimilarityMat", "C", "Side Effects"),
    ("atc", "ATCSimilarityMat", "D", "ATC"),
    ("sequence", "seqSimilarityMat", "E", "Drug targets sequence alignment"),
    ("ppi", "distSimilarityMat", "F", "Drug targets PPI Distance"),
    ("go", "GOSimilarityMat", "G", "Drug targets GO semantic similarity"),
]
KEYS = [m[0] for m in MEASURES]
KINDS = {"CRD": "CRDInteractionMat", "NCRD": "NCRDInteractionMat"}
M = len(MEASURES)
SEED = 20120717  # the paper's publication date; every random draw derives from it


def load(data):
    sims = [np.loadtxt(os.path.join(data, m[1])) for m in MEASURES]
    known = {k: np.loadtxt(os.path.join(data, f)) != 0 for k, f in KINDS.items()}
    return sims, known


def columns(keep):
    """Feature columns that use only the measures in `keep` (names)."""
    idx = [KEYS.index(k) for k in keep]
    return [M * i + j for i in idx for j in idx]


def rng_for(*parts):
    """A generator that depends only on the seed and the labels given, not on run order."""
    words = [SEED]
    for p in parts:
        words.append(int.from_bytes(str(p).encode(), "little") % (2**32) if not isinstance(p, int) else p)
    return np.random.default_rng(words)


def all_pairs(n):
    a, b = np.triu_indices(n, 1)
    return np.stack([a, b], axis=1)


def dump(obj, path):
    with open(path, "w") as f:
        json.dump(obj, f, indent=1)
        f.write("\n")


def r6(x):
    return round(float(x), 6)
