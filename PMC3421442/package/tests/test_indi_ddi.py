"""Tests for the installed package. They use only the package and its bundled data.

check_package.py runs them from a copy outside the source tree, so they test the installed wheel.
"""

import csv
import subprocess
import sys

import indi_ddi as indi
import numpy as np
import pytest

NAMES = ["structure", "target"]


def example():
    sims = [indi.read_matrix(indi.example_path(f"similarity_{n}.tsv")) for n in NAMES]
    known = indi.read_matrix(indi.example_path("interactions.tsv"))
    return sims, known


def expected():
    with open(indi.example_path("expected_features.csv"), newline="") as f:
        rows = list(csv.DictReader(f))
    cols = indi.feature_names(NAMES)
    return np.array([[float(r[c]) for c in cols] for r in rows])


def test_example_input_gives_expected_features():
    sims, known = example()
    feats = indi.pair_features(sims, known, indi.read_pairs(indi.example_path("query_pairs.csv")))
    assert feats.shape == (20, 4)
    assert np.abs(feats - expected()).max() < 1e-9


def test_command_line_matches_expected_features(tmp_path):
    out = tmp_path / "features.csv"
    cmd = [sys.executable, "-m", "indi_ddi", "features", "--known", str(indi.example_path("interactions.tsv")),
           "--pairs", str(indi.example_path("query_pairs.csv")), "-o", str(out)]
    for n in NAMES:
        cmd += ["--similarity", f"{n}={indi.example_path(f'similarity_{n}.tsv')}"]
    subprocess.run(cmd, check=True)
    with open(out, newline="") as f:
        rows = list(csv.DictReader(f))
    got = np.array([[float(r[c]) for c in indi.feature_names(NAMES)] for r in rows])
    assert np.abs(got - expected()).max() < 1e-9


def test_a_known_pair_does_not_score_itself():
    sims, known = example()
    pair = indi.known_pairs(known)[:1]
    with_self = indi.pair_features(sims, known, pair, exclude_self=False)
    without = indi.pair_features(sims, known, pair)
    assert np.allclose(with_self[0, [0, 3]], 1.0)  # S(d, d) = 1 on both sides
    assert (without <= with_self + 1e-12).all() and without[0, 0] < 1.0


def test_auc_and_best_f1_on_a_textbook_case():
    assert indi.auc([0.1, 0.4, 0.35, 0.8], [0, 0, 1, 1]) == pytest.approx(0.75)
    assert indi.auc([1, 1, 1, 1], [0, 1, 0, 1]) == pytest.approx(0.5)
    b = indi.best_f1([0.9, 0.8, 0.7, 0.2], [1, 1, 0, 1])
    assert b["f1"] == pytest.approx(6 / 7) and b["cutoff"] == pytest.approx(0.2)


def test_logistic_regression_recovers_a_separating_trend():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(2000, 2))
    y = (rng.random(2000) < 1 / (1 + np.exp(-(0.5 + 2 * x[:, 0] - x[:, 1])))).astype(int)
    beta = indi.fit_logistic(x, y)
    assert np.abs(beta - [0.5, 2.0, -1.0]).max() < 0.25


def test_cross_validation_finds_the_planted_interactions():
    sims, known = example()
    r = indi.cross_validate(sims, known, np.random.default_rng(0), folds=5)
    assert r["auc"] > 0.8
    assert len(r["scores"]) == 2 * len(indi.known_pairs(known))


def test_bad_input_raises():
    sims, known = example()
    lopsided = known.copy()
    lopsided[0, 1] = 1 - lopsided[1, 0]
    with pytest.raises(ValueError, match="symmetric"):
        indi.pair_features(sims, lopsided, [[0, 1]])
    with pytest.raises(ValueError, match="two different drugs"):
        indi.pair_features(sims, known, [[3, 3]])
    with pytest.raises(ValueError, match="too few"):
        indi.cross_validate(sims, np.zeros_like(known), np.random.default_rng(0))
