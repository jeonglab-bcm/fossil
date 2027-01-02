"""indi_ddi: INDI, similarity-based inference of drug-drug interactions.

Implemented from the text of:
Gottlieb A, Stein GY, Oron Y, Ruppin E, Sharan R. INDI: a computational framework for inferring drug
interactions and their associated recommendations. Mol Syst Biol 8:592 (2012). doi:10.1038/msb.2012.26
"""

from importlib import resources
from pathlib import Path

from .core import (
    assign_folds,
    auc,
    best_f1,
    cross_validate,
    cv_scores,
    feature_names,
    fit_logistic,
    known_pairs,
    naive_scores,
    nonredundant_drugs,
    pair_features,
    predict_logistic,
    read_matrix,
    read_pairs,
    roc_curve,
    sample_negatives,
    score_all_pairs,
    write_scores,
)

__version__ = "0.1.0"

__all__ = [
    "assign_folds",
    "auc",
    "best_f1",
    "cross_validate",
    "cv_scores",
    "example_path",
    "feature_names",
    "fit_logistic",
    "known_pairs",
    "naive_scores",
    "nonredundant_drugs",
    "pair_features",
    "predict_logistic",
    "read_matrix",
    "read_pairs",
    "roc_curve",
    "sample_negatives",
    "score_all_pairs",
    "write_scores",
]


def example_path(name: str = "interactions.tsv") -> Path:
    """Path of a bundled example file. See data/README.md for what each file is."""
    path = resources.files(__name__) / "data" / name
    if not path.is_file():
        raise FileNotFoundError(f"no bundled example file {name!r}")
    return Path(str(path))
