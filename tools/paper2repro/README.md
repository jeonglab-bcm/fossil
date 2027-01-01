# Paper2Repro checkers

Copies of three scripts of the Paper2Repro skill
([jeonglab-bcm/Paper2Repro](https://github.com/jeonglab-bcm/Paper2Repro), `skills/paper2agent/paper2repro/scripts/`,
commits 727d35e and 6bbac1a, MIT licence, © 2025 Jiacheng Miao), so a reproduction's pipeline and CI can run them from this
repository:

| Script | Use |
| --- | --- |
| `check_results.py` | Validate a paper's `<PMCID>/results.json` (schema `paper2repro/results/v1`), compute each verdict and the summary (`--write`), print the Markdown table (`--markdown`). Not to be confused with `tools/check_results.py`, which checks `figure-reproduction/results.json` against outputs. |
| `compare_runs.py` | Compare a fresh pipeline run with the committed outputs (numbers within tolerance, images by decoded pixels). |
| `check_package.py` | Build a paper's Python package, install it in a fresh environment, run its tests and its tutorial. |

`check_results.py` has one change from 727d35e: an item's `review` block (verdict, the verdict it overrules,
reviewer, link to the review) sets the item's verdict, and the check fails when the numbers later give another
verdict than the one reviewed.

A `results.json` that carries the paper's `claims` was written by the skill's newer checker, 0.9.1.
`check_results.py` hands such a file, with the same arguments, to `check_results_v091.py`, from
0.9.1 (Paper2Repro commit 6bbac1a) with support for the early top-level `claims_summary` and `for_review`
counts in PMC1800866. Both formats are checked against the computed counts. The ready gate and
the pipeline compute the same verdicts: a field's `noise.runs` counts towards its verdict, a `review` needs a
`reason {kind, text}`, a figure with a picture of ours needs `layout`, and the summary counts `claims` and
`for_review`. Files without `claims` are checked exactly as before.

`python3 tools/check_paper_results.py --base origin/main` checks all paper-level results in CI, including
papers without `figure-reproduction/results.json`. It applies the shared frame rules to legacy figures too.
An unchanged figure already missing layout or carrying an invalid threshold on the base is reported for
backfill, not treated as a new failure. Changing the figure evidence or its picture removes that exemption.
Omit `--base` for a strict inventory. Neither command runs a paper or updates its results.
