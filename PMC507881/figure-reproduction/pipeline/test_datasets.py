"""Regression tests of datasets.genome(): the ORF coordinates read from the headers of SGD's orf_coding file.

Run: pytest PMC507881/figure-reproduction/pipeline/test_datasets.py

The headers below are copied from the two releases the pipeline reads (R20-1-1 of June 2001, R27-1-1 of
October 2003). An ORF with introns lists every exon; a first version of the reader stopped at the first exon
and took the rest of the line, "reverse complement" included, as a comment, so that YAL001C came out as
(147591, 147660, "+") in place of (147591, 151163, "-").
"""
import io
import tarfile

import pytest

import datasets as D

# header -> (name, chromosome number, lowest coordinate, highest coordinate, strand)
R20 = {
    # one interval, both strands
    "ORFN:Q0010 Q0010, Chr Mito from 3952-4338": ("Q0010", 17, 3952, 4338, "+"),
    "ORFN:YAL005C SSA1, Chr I from 139501-141429, reverse complement": ("YAL005C", 1, 139501, 141429, "-"),
    # two intervals, both strands
    "ORFN:YAL003W EFB1, Chr I from 142172-142251,142618-143158": ("YAL003W", 1, 142172, 143158, "+"),
    "ORFN:YAL001C TFC3, Chr I from 147591-147660,147751-151163, reverse complement": ("YAL001C", 1, 147591, 151163, "-"),
    "ORFN:YBL026W LSM2, Chr II from 170585-170638,170767-171000": ("YBL026W", 2, 170585, 171000, "+"),
    "ORFN:YBL040C ERD2, Chr II from 142074-142095,142193-142830, reverse complement": ("YBL040C", 2, 142074, 142830, "-"),
    # three intervals on the reverse strand, eight on the forward strand
    "ORFN:YDR424C DYN2, Chr IV from 1319376-1319400,1319497-1319519,1319600-1319830, reverse complement":
        ("YDR424C", 4, 1319376, 1319830, "-"),
    "ORFN:Q0045 COX1, Chr Mito from 13818-13986,16435-16470,18954-18991,20508-20984,21995-22246,23612-23746,25318-25342,26229-26701":
        ("Q0045", 17, 13818, 26701, "+"),
}
R27 = {
    "ORFN:YAL002W VPS8 SGDID:S0000002, Chr I from 144002-147532": ("YAL002W", 1, 144002, 147532, "+"),
    "ORFN:YAL005C SSA1 SGDID:S0000004, Chr I from 141433-139505, reverse complement": ("YAL005C", 1, 139505, 141433, "-"),
    "ORFN:YAL003W EFB1 SGDID:S0000003, Chr I from 142176-142255,142622-143162, intron sequence removed":
        ("YAL003W", 1, 142176, 143162, "+"),
    # this release lists a reverse-strand ORF from its start codon down
    "ORFN:YAL001C TFC3 SGDID:S0000001, Chr I from 151167-151098,151007-147595, reverse complement, intron sequence removed":
        ("YAL001C", 1, 147595, 151167, "-"),
    "ORFN:YDR424C DYN2 SGDID:S0002832, Chr IV from 1319829-1319805,1319708-1319686,1319605-1319375, reverse complement, intron sequence removed":
        ("YDR424C", 4, 1319375, 1319829, "-"),
    "ORFN:YBL005W-B YBL005W-B SGDID:S0002147, Chr II from 221292-222596,222598-226560, one base removed to allow translational frameshift":
        ("YBL005W-B", 2, 221292, 226560, "+"),
    "ORFN:YDR034C-D YDR034C-D SGDID:S0007345, Chr IV from 519350-518058,518056-514037, reverse complement, one base removed to allow translational frameshift":
        ("YDR034C-D", 4, 514037, 519350, "-"),
    "ORFN:Q0105 COB SGDID:S0007270, Chr Mito from 36540-36954,37723-37736,39141-39217,40841-41090,42508-42558,43297-43647, intron sequence removed":
        ("Q0105", 17, 36540, 43647, "+"),
}


def _release(folder, release, headers, chromosomes=None, coding="ATGTAA"):
    """A small archive laid out like SGD's: 17 chromosome records and an orf_coding file with the headers given."""
    chromosomes = chromosomes or ["ACGT"] * 17
    files = {f"S288C_reference_sequence_{release}.fsa": "".join(f">chr{i}\n{c}\n" for i, c in enumerate(chromosomes, 1)),
             f"orf_coding_{release}.fasta": "".join(f">{h}\n{coding}\n" for h in headers)}
    with tarfile.open(folder / f"S288C_reference_genome_{release}.tgz", "w:gz") as tar:
        for name, text in files.items():
            info = tarfile.TarInfo(f"S288C_reference_genome_{release}/{name}")
            info.size = len(text.encode())
            tar.addfile(info, io.BytesIO(text.encode()))


@pytest.mark.parametrize("release,headers", [("R20-1-1_20010629", R20), ("R27-1-1_20031001", R27)])
def test_genome_reads_outer_coordinates_and_strand(tmp_path, release, headers):
    _release(tmp_path, release, headers)
    chroms, orfs = D.genome(tmp_path, release)
    assert len(chroms) == 17
    assert orfs == {name: (c, lo, hi, strand) for name, c, lo, hi, strand in headers.values()}


def test_parse_orf_header_keeps_every_interval():
    assert D.parse_orf_header("ORFN:YAL001C TFC3, Chr I from 147591-147660,147751-151163, reverse complement") == (
        "YAL001C", 1, [(147591, 147660), (147751, 151163)], "-")
    assert D.parse_orf_header("ORFN:YAL001C TFC3 SGDID:S0000001, Chr I from 151167-151098,151007-147595, "
                              "reverse complement, intron sequence removed") == (
        "YAL001C", 1, [(151167, 151098), (151007, 147595)], "-")
    assert D.parse_orf_header("ORFN:YAL003W EFB1, Chr I from 142172-142251,142618-143158") == (
        "YAL003W", 1, [(142172, 142251), (142618, 143158)], "+")
    assert D.parse_orf_header("ORFN:Q0010 Q0010, Chr Mito from 3952-4338") == ("Q0010", 17, [(3952, 4338)], "+")


def test_upstream_of_a_reverse_strand_orf_with_an_intron(tmp_path):
    """The start codon of a reverse-strand ORF is at its highest coordinate: the upstream sequence lies beyond
    the last interval listed and is read on the reverse strand."""
    release = "R20-1-1_20010629"
    _release(tmp_path, release, ["ORFN:TEST1C TEST1, Chr I from 3-4,7-8, reverse complement"],
             chromosomes=["GGTTGGTTAAAC"] + ["ACGT"] * 16, coding="AACC")
    chroms, orfs = D.genome(tmp_path, release)
    assert orfs["TEST1C"] == (1, 3, 8, "-")
    assert D.upstream_sequences(chroms, orfs, ["TEST1C"], length=3, clip=False) == {"TEST1C": "TTT"}


@pytest.mark.parametrize("head", [
    "ORFN:YAL001C TFC3, Chr I from 147591-147660;147751-151163, reverse complement",  # not a list of intervals
    "ORFN:YAL001C TFC3, Chr I from 147591-147660,147751, reverse complement",          # half an interval
    "ORFN:YAL001C TFC3, Chr XX from 147591-147660",                                    # no such chromosome
])
def test_genome_refuses_a_header_it_cannot_read(tmp_path, head):
    release = "R20-1-1_20010629"
    _release(tmp_path, release, [head])
    with pytest.raises(ValueError, match="YAL001C"):
        D.genome(tmp_path, release)
