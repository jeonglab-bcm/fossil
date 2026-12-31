import copy
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pilot import PAPER, compare, validate_tree


class Pilot(unittest.TestCase):
    def setUp(self):
        self.base = json.loads((Path(__file__).resolve().parents[1] / PAPER / "results.json").read_text())
        self.run = copy.deepcopy(self.base)
        for row in self.run["items"]:
            row.pop("review", None)
        self.ledger = {"tokens_all": {"total": 10}, "wall_clock_minutes": 2, "cost_usd": 1.25}

    def test_all_ids_required_and_order_independent(self):
        self.run["items"].reverse()
        self.assertEqual(compare(self.base, self.run, self.ledger)["matched"], 28)
        self.run["items"].pop()
        with self.assertRaises(ValueError):
            compare(self.base, self.run, self.ledger)

    def test_no_hand_overrides_or_changed_verdicts(self):
        with self.assertRaises(ValueError):
            compare(self.base, self.base, self.ledger)
        self.run["items"][0]["verdict"] = "invalid"
        with self.assertRaises(ValueError):
            compare(self.base, self.run, self.ledger)

    def test_cost_must_be_measured_and_bounded(self):
        for cost in (None, True, -1, 51, float("nan")):
            with self.assertRaises(ValueError):
                compare(self.base, self.run, dict(self.ledger, cost_usd=cost))

    def test_unrelated_paths_and_symlinks(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / PAPER).mkdir()
            validate_tree(root)
            (root / "extra").touch()
            with self.assertRaises(ValueError):
                validate_tree(root)
            (root / "extra").unlink()
            (root / PAPER / "ref").symlink_to("/tmp")
            with self.assertRaises(ValueError):
                validate_tree(root)
