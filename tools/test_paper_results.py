import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from check_results import compare, pick
from check_paper_results import ROOT, figure_errors


class FigureChecks(unittest.TestCase):
    def setUp(self):
        self.figure = {
            "id": "fig.1", "kind": "figure", "method": "pixels",
            "outputs": ["plot.png"], "pixels": {"threshold": 0.95},
            "layout": {"panel_size_difference_px": [0, 0], "ink_outside_frame": 0,
                       "axes": [{"axis": "x", "published": [0, 1], "ours": [0, 1]}]},
        }

    def test_frame(self):
        self.assertFalse(figure_errors(self.figure))
        self.figure["layout"]["axes"][0]["ours"] = [0, 2]
        self.assertTrue(figure_errors(self.figure))
        self.figure["layout"]["axes"][0]["ours"] = [0, 1]
        self.figure["layout"]["panel_size_difference_px"] = [10, 0]
        self.assertTrue(figure_errors(self.figure))

    def test_threshold(self):
        for threshold in (1.0046, -1, float("nan"), True):
            self.figure["pixels"]["threshold"] = threshold
            self.assertTrue(figure_errors(self.figure))

    def test_only_unchanged_legacy_figure_can_lack_layout(self):
        del self.figure["layout"]
        previous = deepcopy(self.figure)
        self.assertTrue(figure_errors(self.figure))
        self.assertFalse(figure_errors(self.figure, previous))
        self.assertTrue(figure_errors(self.figure, previous, {"plot.png"}))
        self.figure["pixels"]["threshold"] = 0.9
        self.assertTrue(figure_errors(self.figure, previous))

    def test_old_bad_threshold_is_not_a_new_default(self):
        self.figure["pixels"]["threshold"] = 1.0046
        self.assertTrue(figure_errors(self.figure))
        self.assertFalse(figure_errors(self.figure, deepcopy(self.figure)))
        self.assertTrue(figure_errors(self.figure, deepcopy(self.figure), {"plot.png"}))

    def test_dotted_key_and_small_number(self):
        self.assertEqual(pick({"a.b": [1], "a": {"b": [2]}}, "a.b.0"), 1)
        self.assertFalse(compare(1e-16, 2e-16, None)[0])

    def test_legacy_claim_counts_are_checked_not_ignored(self):
        paper = ROOT / "PMC1800866"
        data = json.loads((paper / "results.json").read_text())
        # Exercise the old format even if a later migration moves the fields.
        if "claims_summary" not in data:
            data["claims_summary"] = data["summary"].pop("claims")
            data["for_review"] = data["summary"].pop("for_review", 0)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.json"
            cmd = [sys.executable, str(ROOT / "tools/paper2repro/check_results.py"),
                   str(path), "--root", str(paper)]
            for field in ("claims_summary", "for_review"):
                bad = dict(data, **{field: -1})
                path.write_text(json.dumps(bad))
                result = subprocess.run(cmd, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"{field} is out of date", result.stderr)
                subprocess.run(cmd + ["--write"], check=True, capture_output=True)
                self.assertEqual(json.loads(path.read_text()), data)
