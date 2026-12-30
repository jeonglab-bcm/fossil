"""Fill the Results sections of PMC4110735/README.md and figure-reproduction/README.md from results.json.

Usage: readme_results.py RESULTS_JSON   (run from the repository root after the pipeline)
Everything between <!--RESULTS--> and <!--/RESULTS--> is replaced: the summary line, the table that
check_results.py --markdown prints, the paper's claims with their results, and the claims line
(results_notes.json, its numbers filled in by build_results.py: output/page.json).
"""
import json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
res = sys.argv[1]
md = subprocess.run([sys.executable, str(HERE / "check_results.py"), res, "--markdown", "--skip-files"],
                    capture_output=True, text=True).stdout
table = "\n".join(l for l in md.splitlines() if l.startswith("|"))
summary = next(l for l in md.splitlines() if "exact" in l and "open cause" in l and not l.startswith("|"))
R = json.loads(Path(res).read_text())
notes = {"page": json.loads((HERE.parent / "output" / "page.json").read_text())}
review = [l for l in md.splitlines() if l.startswith("- ")]
claims = "\n".join(["| Claim of the paper | Where | Result on our run | Test |", "| --- | --- | --- | --- |"] +
                   [f"| {c['text']} | {c['where']} | {c['result']} | {c['test']} |" for c in R.get("claims", [])])
block = (f"<!--RESULTS-->\n\n{R['summary']['items']} results. {summary}\n\n{table}\n\n{claims}\n\n"
         + ("Left for a person to decide:\n\n" + "\n".join(review) + "\n\n" if review else "")
         + f"{notes['page']['claims_line']}\n\n<!--/RESULTS-->")
for p in (HERE.parent.parent / "README.md", HERE.parent / "README.md"):
    s = p.read_text()
    s = re.sub(r"<!--RESULTS-->.*?<!--/RESULTS-->", block, s, flags=re.S) if "<!--/RESULTS-->" in s else s.replace("<!--RESULTS-->", block)
    p.write_text(s)
    print("wrote", p)

# the row in the repository's README table: counts from the summary
sm = R["summary"]
status = (f"{sm['exact']} exact, {sm['agrees']} agree, {sm['partly']} partly, " + (f"{sm['inconclusive']} inconclusive, " if sm.get('inconclusive') else "") + f"{sm['differs']} differ, "
          f"{sm['not_attempted']} not attempted"
          + (f", {sm['reviewed']} set by a reviewer" if sm.get("reviewed") else "") + f"; {sm['open_causes']} open causes (`results.json`): Figs 2, 3 and 7 redrawn on the published pixels; "
          f"GeCON rebuilt (`gecon`) ranks the DREAM time-series pairs at chance, so the main claim does not hold (on knockout data it leads on most datasets, with other values); "
          f"Fig. 6's modules not identified; GeneNetWeaver's simulation ported")
top = HERE.parent.parent.parent / "README.md"
s = top.read_text()
s = re.sub(r"(\| \[`PMC4110735`\]\(PMC4110735/\) \|[^\n]*\| )(<!--PMC4110735-status-->|[^|\n]*)( \|)", lambda m: m.group(1) + status + "<!--PMC4110735-status-->" + m.group(3), s)
top.write_text(s)
print("wrote", top)
