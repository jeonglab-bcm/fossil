#!/usr/bin/env python3
"""Merge results_notes.json (written by hand) with the numbers of a run into results.json, then let
check_results.py compute the verdicts and the summary.

In the notes, a value field gives ``"observed_from": "FILE:PATH"`` and a pixel item gives
``"pixels_from": "FILE:PATH"``; FILE is relative to the run folder and PATH is a dotted path into
its JSON (list items by index). ``"observed_map"`` turns an observed number into a string such as
"yes"/"no" by a comparison: {"op": ">", "than_from": "FILE:PATH"} or {"op": ">", "than": 0.5}.
A pixel item may add ``"controls_from"``: [{name, kind, score_from: FILE:PATH}], controls scored by another
step (the training variants of sensitivity.py), appended to its controls.
A check item gives ``"check_from"`` for its ``passed`` and ``detail``; a figure gives ``"layout_from"``
for its ``layout`` (results-json.md, Layout), and may give ``"values_from"`` for a ``values`` block
computed by a step (fields and tolerance), next to its pixel score.
Any string of an item or a claim may cite a number of the run as ``{{FILE:PATH}}`` or
``{{FILE:PATH|FORMAT}}`` (a Python format spec; floats default to 3 decimals), so the prose of a
cause is written from the numbers and cannot drift from them.
A claim (top-level ``claims`` of the notes) gives ``"result_from"``: a list of FILE:PATH refs to
"yes"/"no" answers our code computed; its ``result`` is holds when all are yes, fails when none is,
partly otherwise, and ``observed`` lists each answer.

Usage: build_results.py RUN_DIR OUT_JSON
"""
import copy
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NOTES = HERE.parent / "results_notes.json"


def lookup(run, ref):
    f, _, path = ref.partition(":")
    obj = json.load(open(Path(run) / f))
    parts = path.split(".") if path else []
    i = 0
    while i < len(parts):
        if isinstance(obj, list):
            if "=" in parts[i]:  # key=value picks the list item whose key equals value (the value may hold dots)
                for j in range(len(parts), i, -1):
                    k, v = ".".join(parts[i:j]).split("=", 1)
                    hit = next((x for x in obj if str(x.get(k)) == v), None)
                    if hit is not None:
                        obj, i = hit, j
                        break
                else:
                    raise KeyError(f"{ref}: no list item {parts[i]!r}")
            else:
                obj = obj[int(parts[i])]
                i += 1
            continue
        # keys may contain dots ("fig3.a", "CHDE Zn3.area"): take the longest key that exists
        for j in range(len(parts), i, -1):
            key = ".".join(parts[i:j])
            if key in obj:
                obj = obj[key]
                i = j
                break
        else:
            raise KeyError(f"{ref}: no key {parts[i]!r}")
    return obj


TEMPLATE = re.compile(r"\{\{(.+?)\}\}")
FORMAT_SPEC = re.compile(r"[<>=^]?[+\- ]?#?0?\d*[,_]?(\.\d+)?[bcdeEfFgGnosxX%]?")


def fill(run, obj):
    """Replace {{FILE:PATH|FORMAT}} in every string of obj with the run's number (FORMAT after the last |)."""
    if isinstance(obj, str):
        def sub(m):
            ref, spec = m.group(1), None
            if "|" in ref and FORMAT_SPEC.fullmatch(ref.rsplit("|", 1)[1]):
                ref, spec = ref.rsplit("|", 1)
            v = lookup(run, ref.strip())
            if spec is not None:
                return format(v, spec)
            return f"{v:.3f}" if isinstance(v, float) else str(v)
        return TEMPLATE.sub(sub, obj)
    if isinstance(obj, list):
        return [fill(run, x) for x in obj]
    if isinstance(obj, dict):
        return {k: fill(run, v) for k, v in obj.items()}
    return obj


def compare(a, op, b):
    return {">": a > b, ">=": a >= b, "<": a < b, "==": a == b}[op]


def observed(run, field):
    v = lookup(run, field["observed_from"])
    m = field.get("observed_map")
    if m:
        than = lookup(run, m["than_from"]) if "than_from" in m else m["than"]
        if "plus_from" in m:
            than = than + sum(lookup(run, r) for r in m["plus_from"])
        if "minus_from" in m:
            v = v - lookup(run, m["minus_from"])
        return m.get("true", "yes") if compare(v, m["op"], than) else m.get("false", "no")
    rnd = field.get("round")
    if rnd is not None and isinstance(v, (int, float)):
        v = round(v, rnd)
    return v


def main(run, out):
    notes = json.load(open(NOTES))
    res = {"schema": "paper2repro/results/v1", "paper": notes["paper"], "run": notes["run"],
           "session": {"ledger": "session/ledger.json"}, "skill": notes["skill"], "items": []}
    for it in notes["items"]:
        it = copy.deepcopy(it)
        if "values" in it:
            for f in it["values"]["fields"]:
                if "observed_from" in f:
                    f["observed"] = observed(run, f)
                    for k in ("observed_from", "observed_map", "round"):
                        f.pop(k, None)
        if "pixels_from" in it:
            p = lookup(run, it.pop("pixels_from"))
            thr = it["pixels"]["threshold"]
            it["pixels"] = {k: p[k] for k in ("tolerance_px", "dpi", "published_near_ours", "ours_near_published", "controls")}
            if "per_series" in p:  # each series of ours against its own published series
                it["pixels"]["per_series"] = p["per_series"]
            it["pixels"]["threshold"] = thr
        if "values_from" in it:  # value fields computed by a step (evaluate.py: the curves as numbers)
            v = lookup(run, it.pop("values_from"))
            it["values"] = {"fields": v["fields"], "tolerance": v["tolerance"]}
            if "controls" in v:  # wrong inputs scored as values (fields matched); check_results.py has no rule for them, the prose reports them
                it["values"]["controls"] = v["controls"]
        for c in it.pop("controls_from", []):  # controls scored by another step (sensitivity.py's training variants)
            it["pixels"]["controls"].append({"name": c["name"], "kind": c["kind"], "score": lookup(run, c["score_from"])})
        if "layout_from" in it:  # the figure script's record that ours is on the published frame
            it["layout"] = lookup(run, it.pop("layout_from"))
        if "check_from" in it:
            c = lookup(run, it.pop("check_from"))
            it["check"] = {"passed": bool(c["passed"]), "detail": c["detail"]}
        res["items"].append(fill(run, it))
    claims = []
    for c in notes.get("claims", []):
        c = copy.deepcopy(c)
        answers = [(ref, lookup(run, ref)) for ref in c.pop("result_from")]
        bad = [ref for ref, a in answers if a not in ("yes", "no")]
        if bad:
            raise ValueError(f"claim {c['id']}: {bad} must be yes or no")
        yes = sum(a == "yes" for _, a in answers)
        c["result"] = "holds" if yes == len(answers) else ("fails" if yes == 0 else "partly")
        c["observed"] = {ref: a for ref, a in answers}
        claims.append(fill(run, c))
    if claims:
        res["claims"] = claims
    Path(out).write_text(json.dumps(res, indent=1) + "\n")
    root = HERE.parent.parent  # the paper folder, for the outputs' paths
    rc = subprocess.run([sys.executable, str(HERE / "check_results.py"), out, "--write", "--root", str(root), "--skip-files"]).returncode
    sys.exit(rc)


if __name__ == "__main__":
    main(*sys.argv[1:3])
