#!/usr/bin/env python3
"""Write the results table (check_results.py --markdown on ../results.json) into the READMEs, and
the paper's verdict into its front-page row (index.json).

  update_readmes.py PAPER_DIR

PAPER_DIR/README.md gets the summary line and a short table (item, verdict, measure) between
<!--RESULTS-SUMMARY--> markers and results_notes.json's "readme_summary" between <!--RESULTS-PROSE-->
markers; figure-reproduction/README.md gets the full table (with the causes) between
<!--RESULTS-TABLE--> markers, "readme_findings" between <!--RESULTS-PROSE--> markers and "readme_limits"
between <!--RESULTS-LIMITS--> markers;
PAPER_DIR/index.json's verdict is agrees when every attempted item is exact or agrees and partly
otherwise, with the notes' "site_note". The numbers the prose quotes are filled in from the
committed outputs (facts.py). Run it after results.json changes; never edit those parts by hand.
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
r = subprocess.run([sys.executable, here / "check_results.py", paper / "results.json", "--markdown", "--root", paper],
                   capture_output=True, text=True, check=True)
lines = [l for l in r.stdout.splitlines() if l.startswith("|")]
# the count line ("1 exact, 13 agrees, ...; 39 open causes."), not the notes for a person that follow it
summary = [l for l in r.stdout.splitlines() if re.match(r"\d+ \w+, .*open causes", l)][-1]
short = ["| " + " | ".join([c.strip() for c in l.strip("|").split("|")][:3]) + " |" for l in lines]
# the items a person must decide ("For a person:" and its list), which follow the count line
out = r.stdout.splitlines()
person = []
if "For a person:" in out:
    k = out.index("For a person:")
    person = ["", "For a person to decide:", ""] + [l for l in out[k + 1:] if l.startswith("- ")]
person = "\n".join(person)


def put(path, tag, body, sep="\n"):
    s = path.read_text()
    new, n = re.subn(rf"<!--{tag}-->.*?<!--/{tag}-->", f"<!--{tag}-->{sep}{body}{sep}<!--/{tag}-->", s, flags=re.S)
    if n != 1:
        raise SystemExit(f"{path}: marker {tag} found {n} times")
    path.write_text(new)


put(paper / "README.md", "RESULTS-SUMMARY", summary + "\n\n" + "\n".join(short) + ("\n" + person if person else ""))
put(paper / "figure-reproduction" / "README.md", "RESULTS-TABLE", summary + "\n\n" + "\n".join(lines) + ("\n" + person if person else ""))
notes = facts.fill_all(json.load(open(paper / "figure-reproduction" / "results_notes.json")),
                       facts.load(paper / "figure-reproduction" / "output"))
res = json.load(open(paper / "results.json"))
put(paper / "README.md", "RESULTS-PROSE", "\n\n".join(notes["page"]["readme_summary"]))
put(paper / "figure-reproduction" / "README.md", "RESULTS-PROSE", "\n\n".join(notes["page"]["readme_findings"]))
put(paper / "figure-reproduction" / "README.md", "RESULTS-LIMITS", "\n".join("- " + t for t in notes["page"]["readme_limits"]))
attempted = [i["verdict"] for i in res["items"] if i["verdict"] != "not_attempted"]
v = "agrees" if all(x in ("exact", "agrees") for x in attempted) else "partly"
ix = paper / "index.json"
row = json.load(open(ix))
row["verdict"] = {"v": v, "note": notes["site_note"]}
ix.write_text(json.dumps(row, indent=2, ensure_ascii=False) + "\n")
print("READMEs and front-page row updated:", summary)
