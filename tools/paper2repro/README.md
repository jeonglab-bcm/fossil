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

`check_results.py` is the unchanged file of the skill's version 0.9.1 (Paper2Repro commit 6bbac1a); the other two
are as at 727d35e and are the same in 0.9.1. It is the checker a paper's own pipeline copies, so the ready
gate and the pipeline compute the same verdicts: a field's `noise.runs` counts towards its verdict, a `review`
block sets the item's verdict and needs a `reason {kind, text}`, a figure with a picture of ours needs
`layout`, and the summary counts `claims` and `for_review`.

The two newer rules (`layout`, `reason`) are not met by most `results.json` files written before 0.9.1. The
ready gate runs this checker only on the papers a pull request changes, so such a file fails only when a pull
request next changes it.
