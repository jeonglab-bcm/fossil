"""Tests of combireg against the bundled example, whose expected output is computed without the package
(scripts/make_example_data.py), and against textbook values."""

import json
import math
import subprocess
import sys

import numpy as np
import pytest

import combireg as cr


@pytest.fixture(scope="module")
def example():
    seqs = cr.read_fasta(cr.example_path("promoters.fasta"))
    return {
        "seqs": seqs,
        "P": cr.Promoters(seqs),
        "chip": cr.read_chip(cr.example_path("chip.csv")),
        "sets": cr.read_gene_sets(cr.example_path("gene_sets.csv")),
        "background": cr.read_gene_list(cr.example_path("background.txt")),
        "expression": cr.read_expression(cr.example_path("expression.csv")),
        "expected": json.loads(cr.example_path("expected.json").read_text()),
    }


def test_words():
    assert cr.revcomp("AACGCGT") == "ACGCGTT"
    assert cr.canonical("TTGTTTAC") == cr.canonical("GTAAACAA") == "GTAAACAA"
    assert cr.is_simple_repeat("CAACAAC") and cr.is_simple_repeat("AAAAAA") and cr.is_simple_repeat("ATATATA")
    assert not cr.is_simple_repeat("CAGCAG") and not cr.is_simple_repeat("GTAAACA")


def test_both_strands_and_palindromes():
    P = cr.Promoters({"g1": "AAACGCGTAAAA", "g2": "TTTTACGCGTTT", "g3": "CCCCCCCCCCCC"})
    # ACGCGT is a palindrome: one occurrence per site, not two
    assert cr.word_test(P, "ACGCGT", ["g1", "g2"], ["g3"])["a"] == 2
    # AACGCG occurs forward in g1 and as CGCGTT in g2
    assert cr.word_test(P, "AACGCG", ["g1", "g2"], ["g3"])["a"] == 2
    assert list(cr.Promoters({"g1": "AAACGCGTAAAA", "g2": "CCCC"}).has("CGCGTT")) == [True, False]


def test_chi_square_textbook():
    # Yates' correction on the 2x2 table (12, 5, 7, 9): 0.8317 by hand
    a, b, c, d = 12, 5, 7, 9
    n = a + b + c + d
    by_hand = n * (abs(a * d - b * c) - n / 2) ** 2 / ((a + b) * (c + d) * (a + c) * (b + d))
    assert cr.yates_chi2(a, b, c, d) == pytest.approx(by_hand, rel=1e-12)
    assert cr.chi2_pvalue(3.841458820694124) == pytest.approx(0.05, rel=1e-9)
    assert cr.chi2_log10p(100.0) == pytest.approx(math.log10(math.erfc(math.sqrt(50.0))), abs=1e-9)
    # beyond the reach of floating point the logarithm continues smoothly (asymptotic series)
    assert cr.chi2_pvalue(2000.0) == 0.0 and -440 < cr.chi2_log10p(2000.0) < -430
    assert cr.chi2_log10p(1400.0) == pytest.approx(math.log10(math.erfc(math.sqrt(700.0))), abs=1e-3)


def test_against_scipy():
    stats = pytest.importorskip("scipy.stats")
    table = [[70, 8750], [13, 92597]]
    chi2, p, _, _ = stats.chi2_contingency(table, correction=True)
    assert cr.yates_chi2(70, 8750, 13, 92597) == pytest.approx(chi2, rel=1e-10)
    assert cr.chi2_pvalue(chi2) == pytest.approx(p, rel=1e-6)
    # P(X >= 6) for 11 promoters drawn from 4339 of which 144 are bound
    assert cr.hypergeom_upper(4339, 144, 11, 6) == pytest.approx(stats.hypergeom.sf(5, 4339, 144, 11), rel=1e-9)


def test_hypergeometric_tail():
    K, T, k, t = 50, 12, 9, 4
    exact = sum(math.comb(T, i) * math.comb(K - T, k - i) for i in range(t, min(k, T) + 1)) / math.comb(K, k)
    assert cr.hypergeom_upper(K, T, k, t) == pytest.approx(exact, rel=1e-10)
    assert cr.hypergeom_upper(K, T, k, 0) == pytest.approx(1.0)


def test_single_motifs_of_the_example(example):
    P, sets, chip = example["P"], example["sets"], example["chip"]
    outside = [g for g in example["seqs"] if g not in set(sets["early"]) | set(sets["late"])]
    for e in example["expected"]["single"]:
        pv = chip[e["tf"]]
        fg = [g for g in sets[e["set"]] if pv[g] < 0.01]
        non = [g for g in outside if pv[g] > 0.8]
        w = cr.word_test(P, e["motif"], fg, non)
        assert (w["a"], w["b"], w["c"], w["d"]) == (e["a"], e["b"], e["c"], e["d"])
        assert w["chi2"] == pytest.approx(e["chi2"], rel=1e-10)
        assert w["p"] == pytest.approx(e["p"], rel=1e-6)
        found = cr.single_motifs(P, fg, non, sets["early"] + sets["late"])
        assert found[0]["motif"] == e["motif"]  # the planted motif is the most significant word


def test_combinations_and_tfs_of_the_example(example):
    res = cr.find_regulation(example["seqs"], example["chip"], example["sets"], example["background"], example["expression"])
    got = {(c["set"], tuple(c["motifs"])): c for c in res["combinations"]}
    for e in example["expected"]["combinations"]:
        c = got[(e["set"], tuple(sorted(e["motifs"])))]
        assert (c["a"], c["b"], c["c"], c["d"]) == (e["a"], e["b"], e["c"], e["d"])
        assert c["chi2"] == pytest.approx(e["chi2"], rel=1e-10)
        assert c["p"] == pytest.approx(e["p"], rel=1e-6)
        assert c["genes"] == e["genes"]
        assert c["asd"] < c["asd_of_set"]
    for e in example["expected"]["tfs"]:
        c = got[(e["set"], tuple(sorted(e["motifs"])))]
        tfs = {t["tf"]: t for t in c["tfs"]}
        if e["p"] < 1e-2:
            assert tfs[e["tf"]]["t"] == e["t"] and tfs[e["tf"]]["p"] == pytest.approx(e["p"], rel=1e-9)
        else:
            assert e["tf"] not in tfs


def test_asd_score():
    x = np.array([[1.0, 2.0, 3.0], [2.0, 4.0, 6.0], [3.0, 2.0, 1.0]])
    z = cr.normalize_profiles(x)
    assert np.allclose(z.mean(axis=1), 0) and np.allclose(z.std(axis=1), 1)
    assert cr.asd_score(z[:2]) == pytest.approx(0.0, abs=1e-12)  # two genes with the same shape
    assert cr.asd_score(z) > 0.5
    with pytest.raises(ValueError):
        cr.normalize_profiles(np.array([[1.0, 1.0, 1.0], [1.0, 2.0, 3.0]]))


def test_merging():
    motifs = [{"motif": "GTAAACA", "chi2": 100.0, "rank": 1}, {"motif": "TAAACA", "chi2": 60.0, "rank": 2},
              {"motif": "CCAGCA", "chi2": 50.0, "rank": 3}]
    kept = [m["motif"] for m in cr.merge_motifs(motifs)]
    assert "GTAAACA" in kept and "CCAGCA" in kept and "TAAACA" not in kept


def test_cli(tmp_path, example):
    data = cr.example_path().parent
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, "-m", "combireg", "run", str(data / "promoters.fasta"), "--chip", str(data / "chip.csv"),
                        "--gene-sets", str(data / "gene_sets.csv"), "--background", str(data / "background.txt"),
                        "--expression", str(data / "expression.csv"), "-o", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    rows = cr.read_table(out / "combinations.csv")
    both = next(r_ for r_ in rows if r_["motifs"] == "AACGCGT+GTAAACA")
    e = example["expected"]["combinations"][0]
    assert (both["a"], both["c"]) == (e["a"], e["c"]) and both["tfs"] == "TFA+TFB"
    r = subprocess.run([sys.executable, "-m", "combireg", "--version"], capture_output=True, text=True)
    assert r.stdout.strip() == f"combireg {cr.__version__}"
