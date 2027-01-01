"""Run the shared paper checker on committed results, without rerunning a paper.

Use --base origin/main in CI. Old figures without measurements are reported,
not silently treated as measured. New or revised figures need a valid frame.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from paper2repro.check_results_v091 import check_layout


ROOT = Path(__file__).resolve().parents[1]


def figure_errors(item, old=None, changed=()):
    if item.get("kind") != "figure":
        return []
    # A review or a wording change does not redraw a figure.
    keys = ("id", "kind", "method", "outputs", "pixels", "values", "layout")
    unchanged = (old is not None and all(item.get(k) == old.get(k) for k in keys)
                 and not any(str(Path(p)) in changed for p in item.get("outputs", [])))
    errors = []
    if "layout" in item or not unchanged:
        check_layout(item, errors)
    if item.get("method") == "pixels":
        threshold = (item.get("pixels") or {}).get("threshold")
        if not unchanged and (type(threshold) not in (float, int) or not 0 <= threshold <= 1):
            errors.append(f"{item['id']}: pixel threshold must be between 0 and 1")
    return errors


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


def run_checker(path):
    """Adapt the early claims summary without modifying the paper or the vendored checker."""
    data = json.loads(path.read_text())
    cmd = [sys.executable, "-I", str(ROOT / "tools/paper2repro/check_results.py")]
    if "claims_summary" not in data:
        return subprocess.run([*cmd, str(path)], capture_output=True, text=True)
    # PMC1800866 stored these counts beside summary. Move, never recompute,
    # so stale counts still fail the shared check.
    for source, target in (("claims_summary", "claims"), ("for_review", "for_review")):
        if source in data:
            if target in data["summary"]:
                raise ValueError(f"{path}: duplicate {target} summary")
            data["summary"][target] = data.pop(source)
    with tempfile.TemporaryDirectory() as tmp:
        adapted = Path(tmp) / f"{path.parent.name}.json"
        adapted.write_text(json.dumps(data))
        return subprocess.run([*cmd, str(adapted), "--root", str(path.parent)], capture_output=True, text=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="compare with this commit for pre-existing figure gaps")
    args = parser.parse_args()
    base = git("merge-base", args.base, "HEAD").strip() if args.base else None
    existing = set(git("ls-tree", "-r", "--name-only", base).splitlines()) if base else set()
    changed = set(git("diff", "--name-only", "--no-renames", "-z", base).split("\0")) if base else set()
    failed = False
    files = sorted(ROOT.glob("PMC*/results.json"))
    for path in files:
        name = path.relative_to(ROOT).as_posix()
        paper = path.parent.name
        result = run_checker(path)
        if result.returncode:
            print(f"ERROR {paper}: {result.stderr or result.stdout}", file=sys.stderr)
            failed = True
            continue
        old = {}
        if name in existing:
            original = json.loads(git("show", f"{base}:{name}"))
            old = {i["id"]: i for i in original["items"]}
        edits = {p[len(paper)+1:] for p in changed if p.startswith(paper + "/")}
        deferred = []
        for item in json.loads(path.read_text())["items"]:
            errors = figure_errors(item, old.get(item["id"]), edits)
            if errors:
                failed = True
                for error in errors:
                    print(f"ERROR {paper}: {error}", file=sys.stderr)
            elif figure_errors(item):
                deferred.append(item["id"])
        if deferred:
            print(f"WARN {paper}: existing figure checks to backfill: {', '.join(deferred)}", file=sys.stderr)
    print(f"Checked {len(files)} paper result files")
    return int(failed or not files)


if __name__ == "__main__":
    sys.exit(main())
