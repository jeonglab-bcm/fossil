"""The pipeline's check step.

usage: check_reproduction.py RESULTS_JSON RUN_DIR COMMITTED_OUTPUT REPORT_MD ROOT [COMMITTED_RESULTS]

Fails (exit 1) when
* check_results.py finds a broken rule, a breached pass mark or a stale verdict in results.json;
* the fresh run differs from the committed outputs (compare_runs.py: numbers to a relative 1e-6,
  images by decoded pixels), or results.json differs from the committed one;
* an expected output is missing;
* the package check failed.
Writes REPORT_MD with both tables. ROOT is the folder the items' output paths are relative to.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PANELS = ["fig1a", "fig1b", "fig1c", "fig2", "fig3a", "fig3b", "fig4a", "fig4b", "fig4c",
          "fig6a25", "fig6a15", "fig6a05", "fig6b25", "fig6b15", "fig6b05"]
EXPECTED = ["results.json", "analysis.json", "simulation.json", "simulation_seed2.json", "bootstrap.json", "galactose.json",
            "published_values.json", "comparison.json", "package.json"] \
    + [f"figures/{p}_{kind}.png" for p in PANELS for kind in ("ours", "overlay")]
# package.json holds timings and temporary paths; its pass or fail travels in results.json, which
# is compared. searches.json records one-off searches that the pipeline does not rerun.
IGNORE = ["package.json", "report.md", "site/*", "searches.json"]
TOL = ["--rtol", "1e-6", "--atol", "2e-6"]


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def main() -> int:
    results, rundir, committed, report, root = sys.argv[1:6]
    committed_results = sys.argv[6] if len(sys.argv) > 6 else None
    rundir, committed = Path(rundir), Path(committed)
    failures, parts = [], []

    missing = [name for name in EXPECTED if not (rundir / name).exists()]
    if missing:
        failures.append(f"missing outputs: {', '.join(missing)}")

    code, out = run([sys.executable, str(HERE / "check_results.py"), results, "--markdown", "--root", root])
    parts.append("## What came back\n\n" + out)
    if code:
        failures.append("check_results.py failed")

    pkg = rundir / "package.json"
    if pkg.exists():
        report_json = json.loads(pkg.read_text())
        if not report_json.get("passed"):
            failures.append("the package check failed: " + str(report_json.get("detail", "")))

    if committed.exists():
        code, out = run([sys.executable, str(HERE / "compare_runs.py"), str(rundir), str(committed), *TOL,
                         "--ignore", *IGNORE, "results.json"])
        parts.append("## This run against the committed outputs\n\n" + out)
        if code:
            failures.append("the fresh run differs from the committed outputs")
    else:
        parts.append(f"## This run against the committed outputs\n\nNo committed outputs at {committed}.")

    if committed_results and Path(committed_results).exists():
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp, "fresh"), Path(tmp, "committed")
            a.mkdir()
            b.mkdir()
            shutil.copy(results, a / "results.json")
            shutil.copy(committed_results, b / "results.json")
            code, out = run([sys.executable, str(HERE / "compare_runs.py"), str(a), str(b), *TOL])
        parts.append("## results.json against the committed one\n\n" + out)
        if code:
            failures.append("results.json differs from the committed one")

    text = "# PMC545783\n\n" + "\n\n".join(parts)
    if failures:
        text += "\n\n## Failures\n\n" + "\n".join(f"* {f}" for f in failures) + "\n"
    Path(report).write_text(text)
    print(text)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
