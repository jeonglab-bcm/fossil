"""Write the results tables (check_results.py --markdown on ../results.json) into the READMEs.

Usage: update_readmes.py PAPER_DIR

PAPER_DIR/README.md gets the summary line and a short table (item, verdict, measure) between
<!--RESULTS-SUMMARY--> markers; figure-reproduction/README.md gets the full table (with the causes)
between <!--RESULTS-TABLE--> markers; package/README.md gets the checks between <!--CHECKS--> markers; the
front page's row (PMC1955447/index.json) gets its verdict and note. Every number comes from
results.json or the committed outputs. Run it after results.json changes; never edit those parts by hand.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

paper = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from build_results import facts_of  # noqa: E402
from build_page import main_verdict  # noqa: E402

r = subprocess.run([sys.executable, here / "check_results.py", paper / "results.json", "--markdown", "--root", paper],
                   capture_output=True, text=True, check=True)
lines = [l for l in r.stdout.splitlines() if l.startswith("|")]
summary = [l for l in r.stdout.splitlines() if l and not l.startswith("|") and not l.startswith("OK ")][-1]
short = ["| " + " | ".join([c.strip() for c in l.strip("|").split("|")][:3]) + " |" for l in lines]


def put(path, tag, body, inline=False):
    s = path.read_text()
    sep = "" if inline else "\n"
    new, n = re.subn(rf"<!--{tag}-->.*?<!--/{tag}-->", lambda m: f"<!--{tag}-->{sep}{body}{sep}<!--/{tag}-->", s, flags=re.S)
    if n != 1:
        raise SystemExit(f"{path}: no <!--{tag}--> markers")
    path.write_text(new)


R = json.load(open(paper / "results.json"))
F = facts_of(paper / "figure-reproduction" / "output")
sm = R["summary"]
mv = main_verdict(R)
N = json.load(open(paper / "figure-reproduction" / "results_notes.json"))
from build_results import fill  # noqa: E402
facts = {**F, **sm, "main_verdict": mv}
claim_line = fill(N["page"]["claims_line"], facts)
put(paper / "README.md", "RESULTS-SUMMARY", summary + "\n\n" + "\n".join(short))
put(paper / "figure-reproduction" / "README.md", "RESULTS-TABLE", summary + "\n\n" + "\n".join(lines))
put(paper / "figure-reproduction" / "README.md", "CLAIMS-LINE", claim_line)
put(paper / "README.md", "CLAIMS-LINE", claim_line)
put(paper / "figure-reproduction" / "README.md", "DETAILS", fill(N["readme"]["details"], facts).strip())
put(paper / "README.md", "SUMMARY-PROSE", fill(N["readme"]["summary_prose"], facts).strip())
put(paper / "package" / "README.md", "CHECKS", fill(N["readme"]["package_checks"], facts), inline=True)
# The front page's row (PMC…/index.json, built into site/index.html by tools/build_index.py): the verdict is
# agrees when every attempted item is exact or agrees, partly otherwise; the note comes from the run.
att = [i["verdict"] for i in R["items"] if i["verdict"] != "not_attempted"]
v = "agrees" if all(x in ("exact", "agrees") for x in att) else "partly"
idx_path = paper / "index.json"
idx = json.loads(idx_path.read_text())
idx["verdict"] = {"v": v, "note": fill(N["readme"]["front_note"], facts)}
idx_path.write_text(json.dumps(idx, indent=2, ensure_ascii=False) + "\n")
print("READMEs updated:", summary)
