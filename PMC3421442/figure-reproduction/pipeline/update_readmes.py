"""Write the results tables (check_results.py --markdown on ../results.json) into the READMEs.

Usage: update_readmes.py PAPER_DIR

PAPER_DIR/README.md gets the summary line and a short table (item, verdict, measure) between
<!--RESULTS-SUMMARY--> markers; figure-reproduction/README.md gets the full table (with the causes)
between <!--RESULTS-TABLE--> markers; both get the line on the claims between <!--CLAIMS-LINE--> markers.
Every number comes from results.json. Run it after results.json changes; never edit those parts by hand.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

paper = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
r = subprocess.run([sys.executable, here / "check_results.py", paper / "results.json", "--markdown", "--root", paper],
                   capture_output=True, text=True, check=True)
out = r.stdout.splitlines()
lines = [l for l in out if l.startswith("|")]
summary = next(l for l in out if re.match(r"\d+ exact", l))
short = ["| " + " | ".join([c.strip() for c in l.strip("|").split("|")][:3]) + " |" for l in lines]


def put(path, tag, body, inline=False):
    s = path.read_text()
    sep = "" if inline else "\n"
    new, n = re.subn(rf"<!--{tag}-->.*?<!--/{tag}-->", lambda m: f"<!--{tag}-->{sep}{body}{sep}<!--/{tag}-->", s, flags=re.S)
    if n != 1:
        raise SystemExit(f"{path}: no <!--{tag}--> markers")
    path.write_text(new)


put(paper / "README.md", "RESULTS-SUMMARY", summary + "\n\n" + "\n".join(short))
put(paper / "figure-reproduction" / "README.md", "RESULTS-TABLE", summary + "\n\n" + "\n".join(lines))
sys.path.insert(0, str(here))
from build_page import claims_line  # noqa: E402

line = claims_line(json.load(open(paper / "results.json")))
put(paper / "README.md", "CLAIMS-LINE", line, inline=True)
put(paper / "figure-reproduction" / "README.md", "CLAIMS-LINE", line, inline=True)
al = json.load(open(paper / "figure-reproduction" / "output" / "alignment.json"))["kinds"]
w = al["CRD"]["all_drugs"]
put(paper / "README.md", "WIDE", f"{w['relabelled']['mean']:.4f}±{w['relabelled']['sd']:.4f} ({w['as_given']:.4f} as given in that test)", inline=True)
put(paper / "README.md", "DEGREE", f"{al['CRD']['degree_score']:.4f} for CRDs and {al['NCRD']['degree_score']:.4f} for NCRDs", inline=True)
print("READMEs updated:", summary)
