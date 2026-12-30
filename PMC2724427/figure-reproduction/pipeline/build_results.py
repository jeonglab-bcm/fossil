"""Merge results_notes.json (written by hand) with comparison.json (computed) into results.json.

  build_results.py NOTES COMPARISON OUT_JSON [--package PACKAGE_JSON] [--inputs fetch_inputs.sh]
                   [--env ENV_JSON] [--date YYYY-MM-DD]

Each item takes its label, source, assumptions and cause from the notes, and its method, values,
check, outputs and layout from the comparison. The claims take their text, place, items and test
from the notes and their result from the comparison. The skill and session blocks are copied from the notes
unchanged. check_results.py --write then computes the verdicts and the summary.
"""
import argparse
import json
import re
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("notes")
ap.add_argument("comparison")
ap.add_argument("out")
ap.add_argument("--package")
ap.add_argument("--inputs")
ap.add_argument("--env")
ap.add_argument("--date")
a = ap.parse_args()

notes = json.loads(Path(a.notes).read_text())
comp = json.loads(Path(a.comparison).read_text())["items"]
shared = notes.get("shared_assumptions", {})
items = []
for n in notes["items"]:
    it = {k: n[k] for k in ("id", "label", "kind", "source") if k in n}
    c = comp.get(n["id"], {})
    method = n.get("method") or c.get("method") or "none"
    if n["id"] == "package":
        method = "check"
        if a.package and Path(a.package).exists():
            p = json.loads(Path(a.package).read_text())
            it["check"] = {"passed": bool(p.get("passed")), "detail": p.get("detail", "")}
        else:
            it["check"] = {"passed": False, "detail": "check_package.py report missing"}
    it["method"] = method
    if method != "none":
        for key in ("values", "check", "pixels"):
            if key in c:
                it[key] = dict(c[key])
    if "exceptions" in n and "values" in it:
        it["values"]["exceptions"] = n["exceptions"]
    assumptions = [shared[r] for r in n.get("assumptions_ref", [])] + n.get("assumptions", [])
    if assumptions:
        it["assumptions"] = assumptions
    for key in ("review", "cause", "note"):
        if key in n:
            it[key] = n[key]
    outs = n.get("outputs") or c.get("outputs")
    if outs:
        it["outputs"] = outs
    if "layout" in c:
        it["layout"] = c["layout"]
    for key in ("data_units", "ink", "per_panel"):  # Fig. 1's data units and ink score; Fig. 2's panels
        if key in c:
            it[key] = c[key]
    items.append(it)

# The paper's conclusions (written in the notes), each with the result of its test on our run
# (computed by compare.py)
comp_claims = json.loads(Path(a.comparison).read_text()).get("claims", {})
claims = []
for cl in notes.get("claims", []):
    r = comp_claims.get(cl["id"])
    if r is None:
        raise SystemExit(f"claim {cl['id']}: compare.py computed no result")
    claims.append({**cl, "result": r["result"], "detail": r["detail"]})

run = dict(notes["run"])
if a.date:
    run["date"] = a.date
if a.inputs:
    sh = Path(a.inputs).read_text()
    bases = dict(re.findall(r"^(\w+)=(\S+)", sh, re.M))

    def expand(url):
        for k, v in bases.items():
            url = url.replace(f"${k}/", f"{v}/")
        return url
    run["inputs"] = [{"name": m.group(1), "url": expand(m.group(3)), "sha256": m.group(2),
                      **({"fallback": expand(m.group(4))} if m.group(4) else {})}
                     for m in re.finditer(r"^fetch (\S+) ([0-9a-f]{64}) (\S+)(?: (\S+))?", sh, re.M)]
if a.env and Path(a.env).exists():
    run["environment"] = json.loads(Path(a.env).read_text())
doc = {"schema": "paper2repro/results/v1", "paper": notes["paper"], "run": run, "session": notes["session"],
       "skill": notes["skill"], "items": items}
if claims:
    doc["claims"] = claims
Path(a.out).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
print(f"{len(items)} items")
