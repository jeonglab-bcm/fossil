"""Validate an isolated #133 pilot export against the trusted main checkout."""

import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = "PMC4079617"


def validate_tree(root):
    if root.is_symlink() or list(root.iterdir()) != [root / PAPER] or not (root / PAPER).is_dir():
        raise ValueError("expected only the pilot directory")
    for path in root.rglob("*"):
        if path.is_symlink() or path.name.lower() in {".git", ".gitmodules", ".gitattributes"}:
            raise ValueError("links and git metadata are not allowed")
        if not path.is_dir() and (not path.is_file() or path.stat().st_nlink != 1):
            raise ValueError("expected a regular file")


def compare(base, run, ledger):
    def verdicts(data):
        if data["paper"]["id"] != PAPER:
            raise ValueError("wrong paper")
        rows = {item["id"]: item["verdict"] for item in data["items"]}
        if not rows or len(rows) != len(data["items"]):
            raise ValueError("missing or duplicate items")
        return rows

    if any("review" in item for item in run["items"]):
        raise ValueError("the pilot must compute verdicts without reviewer overrides")
    expected, observed = verdicts(base), verdicts(run)
    if expected != observed:
        changed = [key for key in expected if expected[key] != observed.get(key)]
        raise ValueError(f"missing or changed baseline verdicts: {changed}; extra items: {len(observed.keys() - expected.keys())}")
    metrics = {"cost_usd": ledger["cost_usd"], "minutes": ledger["wall_clock_minutes"],
               "tokens": ledger["tokens_all"]["total"]}
    for key, value in metrics.items():
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"missing or invalid {key}")
    if metrics["cost_usd"] > 50:
        raise ValueError("pilot exceeds $50")
    return dict(metrics, matched=len(expected))


if __name__ == "__main__":
    export = Path(sys.argv[1])
    validate_tree(export)
    paper = export / PAPER
    results = paper / "results.json"
    # Never run checker code from the generated tree.
    subprocess.run([sys.executable, "-I", str(ROOT / "tools/paper2repro/check_results.py"),
                    str(results)], check=True)
    print(json.dumps(compare(json.loads((ROOT / PAPER / "results.json").read_text()),
                             json.loads(results.read_text()),
                             json.loads((paper / "session/ledger.json").read_text()))))
