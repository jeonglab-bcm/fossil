"""Tests for the installed package. They use only the package and its bundled data.

check_package.py runs them from a copy outside the source tree, so they test the installed wheel.
Do not add the source folder to sys.path.
"""

import math
import subprocess
import sys

import ggm3
import numpy as np
import pytest

EXPECTED_SHARED = 43  # of the 44 edges of the paper's Figure 3; see data/README.md


def box_edges(rows):
    box = {r["gene"]: r["box"] for r in ggm3.read_edges(ggm3.example_path("figure3_boxes.csv"))}
    return {tuple(sorted((box[r["gene_a"]], box[r["gene_b"]]))) for r in rows
            if r["edge"] and box[r["gene_a"]] != box[r["gene_b"]]}


def published_edges():
    rows = ggm3.read_edges(ggm3.example_path("figure3_published_edges.csv"))
    return {tuple(sorted((r["a"], r["b"]))) for r in rows}


def example_rows():
    names, x = ggm3.read_expression(ggm3.example_path(), log=True)
    return ggm3.pair_table(names, x)


def test_example_input_gives_the_published_edges():
    rows = example_rows()
    assert len(rows) == 39 * 38 // 2
    published = published_edges()
    assert len(published) == 44
    assert len(published & box_edges(rows)) >= EXPECTED_SHARED


def test_command_line_matches_api(tmp_path):
    out = tmp_path / "pairs.csv"
    subprocess.run([sys.executable, "-m", "ggm3", str(ggm3.example_path()), "--log", "-o", str(out)],
                   check=True)
    cli = ggm3.read_table(out)
    api = example_rows()
    assert [(r["gene_a"], r["gene_b"], r["edge"]) for r in cli] == [(r["gene_a"], r["gene_b"], r["edge"]) for r in api]
    for c, a in zip(cli, api):
        assert math.isclose(c["correlation"], a["correlation"], abs_tol=1e-6)
        assert math.isclose(c["theta"], a["theta"], rel_tol=1e-5, abs_tol=1e-12)


def test_partial_correlation_test_against_the_formula():
    # three variables with known sample correlations: rho_01|2 = (r01 - r02 r12) / sqrt(...)
    rng = np.random.default_rng(1)
    x = rng.normal(size=(50, 3))
    x[:, 1] += 0.8 * x[:, 2]
    x[:, 0] += 0.8 * x[:, 2]
    r = np.corrcoef(x, rowvar=False)
    rho = (r[0, 1] - r[0, 2] * r[1, 2]) / math.sqrt((1 - r[0, 2] ** 2) * (1 - r[1, 2] ** 2))
    from scipy.stats import chi2
    expected = chi2.sf(-50 * math.log(1 - rho**2), 1)
    assert math.isclose(ggm3.triple_pvalues(x)[0, 1, 2], expected, rel_tol=1e-9)


def test_chain_is_recovered():
    # x0 -> x1 -> x2 -> x3: the edges of the chain and no other
    rng = np.random.default_rng(2)
    x = np.empty((2000, 4))
    x[:, 0] = rng.normal(size=2000)
    for k in (1, 2, 3):
        x[:, k] = 0.7 * x[:, k - 1] + rng.normal(size=2000)
    chain = np.zeros((4, 4), dtype=bool)
    for k in range(3):
        chain[k, k + 1] = chain[k + 1, k] = True
    assert (ggm3.frequentist_graph(x)["adjacency"] == chain).all()
    theta = ggm3.latent_graph(x)["theta"]
    # theta of a missing edge is one minus a p-value that is uniform under independence, so it
    # is below the theta of every true edge but not near zero
    off = ~np.eye(4, dtype=bool)
    assert theta[chain].min() > 0.999 and theta[off & ~chain].max() < 0.9
    s = np.cov(x, rowvar=False)
    assert (ggm3.backward_selection(s, 2000)["adjacency"] == chain).all()


def test_candidate_gene_lowers_theta():
    # a hidden common cause: attaching it takes the edge away
    rng = np.random.default_rng(3)
    z = rng.normal(size=(300, 1))
    x = np.hstack([z + 0.5 * rng.normal(size=(300, 1)) for _ in range(2)] + [rng.normal(size=(300, 1))])
    before = ggm3.latent_graph(x)["theta"][0, 1]
    after = ggm3.latent_graph(x, candidates=z)["theta"][0, 1]
    assert before > 0.999 and after < 0.9
    assert list(ggm3.well_attaching(x, z, [(0, 1)])[0]) == [0]


def test_bounded_search_equals_exhaustive_search():
    rng = np.random.default_rng(4)
    a = rng.normal(size=(40, 8))
    a[:, 1] += a[:, 0]
    a[:, 3] += a[:, 2] - a[:, 1]
    s = np.cov(a, rowvar=False)
    fast = ggm3.backward_selection(s, 40, full_path=True)
    slow = ggm3.backward_selection(s, 40, full_path=True, exhaustive=True)
    assert fast["removal_order"] == slow["removal_order"]
    assert (fast["adjacency"] == slow["adjacency"]).all()


def test_newton_search_equals_the_search_by_sweeps():
    # nearly collinear columns, where the sweeps of the fit converge slowly
    rng = np.random.default_rng(5)
    a = rng.normal(size=(60, 10))
    a[:, 1] = a[:, 0] + 0.1 * a[:, 1]
    a[:, 5] = a[:, 4] - a[:, 3] + 0.1 * a[:, 5]
    s = np.cov(a, rowvar=False)
    slow = ggm3.backward_selection(s, 60, full_path=True, exhaustive=True, tol=1e-13)
    fast = ggm3.backward_selection(s, 60, full_path=True, newton=True, tol=1e-13)
    assert fast["removal_order"] == slow["removal_order"]
    assert np.allclose(fast["deviances"], slow["deviances"], rtol=1e-6, atol=1e-7)
    assert (fast["adjacency"] == slow["adjacency"]).all()


def test_adjust_pvalues():
    p = np.array([0.01, 0.04, 0.03, 0.005])
    assert np.allclose(ggm3.adjust_pvalues(p, "fdr"), [0.02, 0.04, 0.04, 0.02])
    assert np.allclose(ggm3.adjust_pvalues(p, "bonferroni"), [0.04, 0.16, 0.12, 0.02])


def test_bad_input_raises(tmp_path):
    with pytest.raises(ValueError):
        ggm3.frequentist_graph(np.zeros((10, 2)))
    with pytest.raises(ValueError):
        ggm3.frequentist_graph(np.array([[1.0, 2.0, np.nan]] * 5))
    with pytest.raises(ValueError):
        ggm3.correlation(np.ones((10, 3)))
    bad = tmp_path / "bad.csv"
    bad.write_text("a,b,c\n1,2,x\n")
    with pytest.raises(ValueError):
        ggm3.read_expression(bad)
    assert subprocess.run([sys.executable, "-m", "ggm3", str(bad)], capture_output=True).returncode == 2
