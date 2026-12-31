"""Write the results tables (check_results.py --markdown on ../results.json) into the READMEs and the front page.

Usage: update_readmes.py PAPER_DIR

PAPER_DIR/README.md gets the summary line and a short table (item, verdict, measure) between
<!--RESULTS-SUMMARY--> markers; figure-reproduction/README.md gets the full table (with the causes) between
<!--RESULTS-TABLE--> markers, the claims between <!--CLAIMS--> markers and the tested readings between
<!--HYPOTHESES--> markers; both get the claims line between <!--CLAIMS-LINE--> markers; package/README.md gets the
checks between <!--CHECKS--> markers; PMC507881/index.json gets the front page's verdict.
Every number comes from results.json or the committed outputs. Run it after results.json changes;
never edit those parts by hand.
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

r = subprocess.run([sys.executable, here / "check_results.py", paper / "results.json", "--markdown", "--root", paper],
                   capture_output=True, text=True, check=True)
lines = [l for l in r.stdout.splitlines() if l.startswith("|")]
summary = next(l for l in r.stdout.splitlines() if re.match(r"\d+ exact, ", l))
review = [l[2:] for l in r.stdout.splitlines() if l.startswith("- ")]
if review:
    summary += f" {len(review)} results whose claims hold while the cause of their gap is open are left for a person to decide."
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
WORD = {"holds": "holds", "partly": "holds in part", "fails": "fails"}
part = [c for c in R["claims"] if c["result"] != "holds"]
claim_line = (f"{F['claims_hold']} of the paper's {F['claims_n']} claims hold on our run"
              + (": " + "; ".join(f"{c['id']} {WORD[c['result']]}" for c in part) if part else "")
              + f". {F['t2_found']} of the 9 combinations of Table 2 come out of our own search and {F['wa_listed']} of the "
                f"{F['wa_cells']} motifs of the website's table are in our lists; {F['wa_exact']} of those p-values and "
                f"{F['t2_exact']} of Table 2's have the printed exponent. Ours finds motifs for {F['regulators_with']} regulators where "
                f"the paper counts {F['regs_site_n']}. The likely cause of the p-values, not proven, is that the upstream sequences and the "
                f"background genes are not exactly the authors'.")
put(paper / "README.md", "RESULTS-SUMMARY", summary + "\n\n" + "\n".join(short))
put(paper / "figure-reproduction" / "README.md", "RESULTS-TABLE", summary + "\n\n" + "\n".join(lines))
put(paper / "figure-reproduction" / "README.md", "CLAIMS-LINE", claim_line)
put(paper / "README.md", "CLAIMS-LINE", claim_line)
ct = ["| Claim | Where | On our run | Rests on |", "| --- | --- | --- | --- |"]
for c in R["claims"]:
    ct.append(f"| {c['id']}: {c['text']} | {c['where']} | {WORD[c['result']]} | {', '.join(c['items'])} |")
put(paper / "figure-reproduction" / "README.md", "CLAIMS", "\n".join(ct))

H = json.load(open(paper / "figure-reproduction" / "output" / "comparison.json"))["hypotheses"]
WHAT = {"main": "the run that is compared", "one_sided": "p-values halved (one-sided)", "bg_ge": "non-targets with p >= 0.8",
        "clip_all": "sequences stopped at every ORF of 2001", "noclip": "sequences never stopped at an ORF",
        "const_log": "constant genes by the SD of log intensities"}
hy = ["| Reading | Web Table A motifs listed | Exponents as printed | Within one | Mean gap | Regulators with motifs | Table 2 exponents | Target genes recovered (ours in all) | Background genes |",
      "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
for name, what in WHAT.items():
    h = H[name]
    w = h["web_table_a"]
    hy.append(f"| {what} | {w['listed']} of {w['cells']} | {w['exact']} | {w['within_one']} | {w['mean_difference']:+.2f} | "
              f"{h.get('regulators', '')} | {h.get('table2_exponents', '')}{' of 9' if 'table2_exponents' in h else ''} | "
              + (f"{h['targets_both']} of {F['targets_published']} ({h['targets_ours']})" if "targets_both" in h else "") + f" | {h.get('constant_background', '')} |")
put(paper / "figure-reproduction" / "README.md", "HYPOTHESES", "\n".join(hy))
put(paper / "package" / "README.md", "CHECKS",
    f"{F['t2_found']} of the 9 combinations of Table 2 come out of its search on the paper's data, with every TF the paper "
    f"prints; {F['wa_listed']} of the {F['wa_cells']} motifs of the website's table are in its lists; its ASD score equals the "
    f"website's to 12 decimals in {F['asd_hit']} of {F['asd_n']} rows. Most p-values of the tables are not the printed ones: {F['wa_exact']} of {F['wa_cells']} "
    f"exponents of the website's table are equal and {F['wa_within_one']} are within one. The likely cause, not proven, is that the "
    f"authors' sequences are lost.", inline=True)

# The front page's verdict (PMC…/index.json): agrees when every attempted item is exact or agrees, partly otherwise.
att = [i["verdict"] for i in R["items"] if i["verdict"] != "not_attempted"]
v = "agrees" if all(x in ("exact", "agrees") for x in att) else "partly"
note = f"{F['t2_found']} of 9 combinations came back; {F['wa_exact']} of {F['wa_cells']} p-values have the printed exponent"
sys.path.insert(0, str(paper.parent / "tools"))
from build_index import set_fields  # noqa: E402

set_fields(paper.name, verdict={"v": v, "note": note})  # the front page is built from it
print("READMEs updated:", summary)
