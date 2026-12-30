"""combireg: over-represented motifs, motif combinations and their transcription factors.

The method of:
Kato M, Hata N, Banerjee N, Futcher B, Zhang MQ. Identifying combinatorial regulation of transcription
factors and binding motifs. Genome Biology 5:R56 (2004). doi:10.1186/gb-2004-5-8-r56

Implemented from the paper and the methods pages of its supplementary website; the authors' program was
never released.
"""

from importlib import resources
from pathlib import Path

from .core import (
    LENGTHS,
    Promoters,
    asd_score,
    canonical,
    chi2_log10p,
    chi2_pvalue,
    combination_test,
    combinations,
    genes_with,
    hypergeom_upper,
    is_simple_repeat,
    merge_combinations,
    merge_motifs,
    normalize_profiles,
    overrepresented_tfs,
    presence_matrix,
    revcomp,
    single_motifs,
    word_test,
    yates_chi2,
)
from .api import constant_genes, find_regulation
from .io import read_chip, read_expression, read_fasta, read_gene_list, read_gene_sets, read_table, write_table

__version__ = "0.1.0"

__all__ = [
    "constant_genes",
    "find_regulation",
    "read_chip",
    "read_expression",
    "read_gene_sets",
    "LENGTHS", "Promoters", "asd_score", "canonical", "chi2_log10p", "chi2_pvalue", "combination_test",
    "combinations", "example_path", "genes_with", "hypergeom_upper", "is_simple_repeat", "merge_combinations",
    "merge_motifs", "normalize_profiles", "overrepresented_tfs", "presence_matrix", "read_fasta",
    "read_gene_list", "read_table", "revcomp", "single_motifs", "word_test", "write_table", "yates_chi2",
]


def example_path(name: str = "promoters.fasta") -> Path:
    """Path of a bundled example file. See data/README.md for what each file is."""
    path = resources.files(__name__) / "data" / name
    if not path.is_file():
        raise FileNotFoundError(f"no bundled example file {name!r}")
    return Path(str(path))
