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
    "## CorScor: gene pairs with joint differential expression (PMC1257471)", "",
    res["paper"]["citation"] + (f" [doi:{res['paper']['doi']}](https://doi.org/{res['paper']['doi']})" if res["paper"].get("doi") and res["paper"]["doi"] not in res["paper"]["citation"] else ""), "",
    "The authors' R package `corscor` was on a page of ETH Zurich that is gone. Checked on 2026-12-30: no copy on CRAN or its archive, "
    "Bioconductor, GitHub, R-Forge, the authors' current pages or in later papers; the Wayback Machine has the page (it lists "
    "`corscor_1.0-2.tar.gz` and `corscor.zip`) but neither file. This adds `PMC1257471/` with the method written again from the text "
    "as the R package `corscor`, a Nextflow pipeline with its CI workflow, `results.json`, the results page and the session ledger. "
    "The paper is CC BY 2.0; only its figures are committed, for comparison. No full text, additional data files or downloaded data are committed.", "",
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
out += ["", "### Wayback Machine", "",
        "It answered this machine with HTTP 429 on 2026-12-30, so it was queried one request at a time. Read: the capture of the "
        "authors' software page. Not captured: the package files. Not done: the capture of the Gruvberger data file "
        "(`ER_data.txt`, 2004) exists, but two downloads about 25 minutes apart were answered with 429 and the block was not worked "
        "around; Additional data file 4 is not attempted for that reason.",
        "", "### Package", "",
        "R, because the paper's method was an R package and rests on R's `cor` and `glm`. "
        '`remotes::install_github("jeonglab-bcm/fossil/PMC1257471/package")`; tutorial: `PMC1257471/package/tutorial/TUTORIAL.md`. ' + package + ".",
        "", "### Run", "",
        "`nextflow run PMC1257471/figure-reproduction/main.nf --outdir results` recomputes everything; nothing is skipped in CI. "
        "CI: `Reproduce PMC1257471` (`.github/workflows/reproduce-pmc1257471.yml`), on x86-64. " + notes["page"]["pr_platform_note"],
        "", "### Session", "",
        f"{led['human_prompts']} prompts (including automated notices), {led['assistant_responses']} responses"
        + (f" (+{sub['assistant_responses']} in subagents)" if sub.get("assistant_responses") else "")
        + f", {led['tool_calls']} tool calls" + (f" (+{sub['tool_calls']})" if sub.get("tool_calls") else "")
        + f"; tokens in / cache write / cache read / out: {tok['input']:,} / {tok['cache_creation']:,} / {tok['cache_read']:,} / {tok['output']:,}; "
        f"wall clock {led['wall_clock_minutes']:.0f} min (`PMC1257471/session/ledger.json`).", "",
        "\U0001F916 Generated with [Claude Code](https://claude.com/claude-code)", ""]
print("\n".join(out))
