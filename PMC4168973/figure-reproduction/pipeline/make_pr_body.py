#!/usr/bin/env python3
"""Write the pull request's description from the committed results, so that it cannot lag behind them.

  make_pr_body.py PAPER_DIR > PAPER_DIR/figure-reproduction/pr-body.md

Everything that carries a number comes from PAPER_DIR/results.json (check_results.py --markdown),
from results_notes.json (its prose, with the numbers filled in from the committed outputs by
facts.py) and from the session ledger. Run it after update_readmes.py; the pull request's
description is this file (gh pr edit --body-file).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

paper = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import facts  # noqa: E402

notes = facts.fill_all(json.load(open(paper / "figure-reproduction" / "results_notes.json")),
                       facts.load(paper / "figure-reproduction" / "output"))
res = json.load(open(paper / "results.json"))
md = subprocess.run([sys.executable, here / "check_results.py", paper / "results.json", "--markdown", "--root", paper],
                    capture_output=True, text=True, check=True).stdout.splitlines()
table = [l for l in md if l.startswith("|")]
k = next(i for i, l in enumerate(md) if re.match(r"\d+ \w+, .*open causes", l))
tail = [l for l in md[k:] if l.strip()]          # the count line and the items for a person
package = next(i for i in res["items"] if i["id"] == "package")["check"]["detail"]
led = json.load(open(paper / "session" / "ledger.json"))
tok, sub = led["tokens"], led.get("subagents", {})
word = {"holds": "holds", "partly": "holds in part", "fails": "does not hold"}
out = [
    "## Pathway deregulation scores and Cox-LASSO for breast cancer relapse (PMC4168973)", "",
    res["paper"]["citation"] + (f" [doi:{res['paper']['doi']}](https://doi.org/{res['paper']['doi']})" if res["paper"].get("doi") and res["paper"]["doi"] not in res["paper"]["citation"] else ""), "",
    "Closes #70", "",
    "The paper's R code was not released. This adds `PMC4168973/` with the pipeline rebuilt from the text as the R package `pdscox`, "
    "a Nextflow pipeline with its CI workflow, `results.json`, the results page and the session ledger. The paper is CC BY 4.0; only its "
    "figures are committed, for comparison. No full text, supplements or downloaded data are committed.", "",
    "**In short:**", ""]
out += ["- " + t for t in notes["page"]["readme_summary"]]
out += ["", "### The paper's conclusions on our run", "", "| Conclusion | On our run | Test | Our run |", "| --- | --- | --- | --- |"]
out += [f"| {c['text']} ({c['where']}) | {word[c['result']]} | {c['test']} | {c.get('our_run', '')} |" for c in res["claims"]]
out += ["", "### What came back", ""] + table + [""] + [tail[0], ""] + tail[1:] + ["", "### Not exact, and why", ""]
for i in res["items"]:
    c = i.get("cause")
    if c and i["verdict"] not in ("exact", "agrees"):
        out.append(f"- **{i['label']}** ({i['verdict'].replace('_', ' ')}): {c['category']}, {c['status']}. {c['summary']}")
out += ["", "### Limits", ""] + ["- " + t for t in notes["page"]["readme_limits"]]
out += ["", "### Package", "",
        "R, because the paper's tools (pathifier, penalized, survival, limma) are R packages. "
        '`remotes::install_github("jeonglab-bcm/fossil/PMC4168973/package")`; tutorial: `PMC4168973/package/tutorial/TUTORIAL.md`. ' + package + ".",
        "", "### Run", "",
        "`nextflow run PMC4168973/figure-reproduction/main.nf --outdir results`. The default run rescores 4 pathways per data set and the first 2 "
        "cross-validation runs of every model from scratch and checks them against the committed ones; `--full` recomputes everything in about "
        "9 hours on 4 cores, longer than a GitHub-hosted job may run, so the full run is local only. CI: `Reproduce PMC4168973` "
        "(`.github/workflows/reproduce-pmc4168973.yml`), on x86_64. " + notes["page"]["pr_platform_note"],
        "", "### Session", "",
        f"{led['human_prompts']} prompts (including automated notices), {led['assistant_responses']} responses"
        + (f" (+{sub['assistant_responses']} in a subagent)" if sub.get("assistant_responses") else "")
        + f", {led['tool_calls']} tool calls" + (f" (+{sub['tool_calls']})" if sub.get("tool_calls") else "")
        + f"; tokens in / cache write / cache read / out: {tok['input']:,} / {tok['cache_creation']:,} / {tok['cache_read']:,} / {tok['output']:,}; "
        f"wall clock {led['wall_clock_minutes']:.0f} min (`PMC4168973/session/ledger.json`). The review rounds that followed are not in the ledger.", ""]
print("\n".join(out))
