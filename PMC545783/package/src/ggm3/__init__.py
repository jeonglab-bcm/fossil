"""ggm3: sparse graphical Gaussian modelling with three-gene subnetworks.

Wille A, Zimmermann P, Vranova E, Furholz A, Laule O, Bleuler S, Hennig L, Prelic A, von Rohr P,
Thiele L, Zitzler E, Gruissem W, Buhlmann P. Sparse graphical Gaussian modeling of the isoprenoid
gene network in Arabidopsis thaliana. Genome Biology 5:R92 (2004). doi:10.1186/gb-2004-5-11-r92
"""

from importlib import resources
from pathlib import Path

from .core import (
    adjust_pvalues,
    backward_selection,
    bootstrap_backward_selection,
    bootstrap_sample,
    correlation,
    fit_graph,
    frequentist_graph,
    latent_graph,
    lr_pvalue,
    pairwise_pvalues,
    triple_pvalues,
    well_attaching,
)
from .io import COLUMNS, pair_table, read_edges, read_expression, read_table, write_table

__version__ = "0.1.0"

__all__ = [
    "COLUMNS",
    "pair_table",
    "read_edges",
    "read_expression",
    "read_table",
    "write_table",
    "adjust_pvalues",
    "backward_selection",
    "bootstrap_backward_selection",
    "bootstrap_sample",
    "correlation",
    "fit_graph",
    "example_path",
    "frequentist_graph",
    "latent_graph",
    "lr_pvalue",
    "pairwise_pvalues",
    "triple_pvalues",
    "well_attaching",
]


def example_path(name: str = "isoprenoid_expression.csv") -> Path:
    """Path of a bundled example file. See data/README.md for what each file is."""
    path = resources.files(__name__) / "data" / name
    if not path.is_file():
        raise FileNotFoundError(f"no bundled example file {name!r}")
    return Path(str(path))
