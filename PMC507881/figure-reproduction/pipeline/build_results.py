"""Merge results_notes.json (written by hand: labels, assumptions, causes, claims) with the numbers of a run into
results.json, then let check_results.py compute every verdict and the summary.

Usage: build_results.py RUN_DIR OUT.json [--environment ENV.json]

Notes items take their numbers from the run folder:
  "fields_from": "comparison.json:items/table1.motifs"   values.fields from that file and key path
  "check_from": "package.json" | "comparison.json:arithmetic"
  "assumptions_from": [...]    shared assumption sets of the notes
  "cause_from": "<name>"       a shared cause of the notes; the item's own "cause_summary" replaces its summary
  "expect_misses": n           how many fields the item's cause explains; the build fails when the run's number
                               differs, so a stale cause cannot reach the page
Every {name} in the notes' prose is filled from the run (facts_of), so no number in the prose is typed.
The claims take their result and the detail of their test from claims.json.
"""
import copy
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NOTES = HERE.parent / "results_notes.json"
FIELD_KEYS = ("name", "expected", "observed", "tolerance")


def get(run, ref):
    f, _, key = ref.partition(":")
    d = json.load(open(Path(run) / f))
    for k in key.split("/") if key else []:
        d = d[k]
    return d


def matches(f):
    sys.path.insert(0, str(HERE))
    from check_results import field_matches
    return field_matches(f, f.get("tolerance") or {"printed": True})


def facts_of(run):
    """Numbers the hand-written notes cite, taken from the run so the prose cannot drift from it."""
    cmp_ = json.load(open(Path(run) / "comparison.json"))
    f = dict(cmp_["facts"])
    for name, h in cmp_["hypotheses"].items():
        for k, v in h.items():
            if isinstance(v, dict):
                for k2, v2 in v.items():
                    f[f"h_{name}_{k2}"] = f"{v2:+.2f}" if k2 == "mean_difference" else v2
            elif not isinstance(v, list):
                f[f"h_{name}_{k}".replace("-", "_")] = v
    for k, v in cmp_["items"].items():
        key = k.replace(".", "_")
        f[f"n_{key}"] = v["summary"]["fields"]
        f[f"hit_{key}"] = v["summary"]["as_printed"]
        f[f"miss_{key}"] = v["summary"]["fields"] - v["summary"]["as_printed"]
    claims = json.load(open(Path(run) / "claims.json"))
    f["claims_n"] = len(claims)
    f["claims_hold"] = sum(c["result"] == "holds" for c in claims.values())
    return f


def fill(obj, facts):
    """Replace {name} for every known fact in every string of obj; fail on an unknown {name}."""
    if isinstance(obj, str):
        def rep(m):
            if m.group(1) not in facts:
                raise KeyError(f"results_notes.json cites an unknown fact {{{m.group(1)}}}")
            return str(facts[m.group(1)])
        return re.sub(r"\{([A-Za-z0-9_]+)\}", rep, obj)
    if isinstance(obj, list):
        return [fill(x, facts) for x in obj]
    if isinstance(obj, dict):
        return {k: fill(v, facts) for k, v in obj.items()}
    return obj


def main():
    args = sys.argv[1:]
    env = None
    if "--environment" in args:
        i = args.index("--environment")
        env = json.load(open(args[i + 1]))
        del args[i:i + 2]
    run, out = args
    notes = json.load(open(NOTES))
    facts = facts_of(run)
    notes = {k: (fill(v, facts) if k in ("items", "assumption_sets", "cause_sets", "claims") else v) for k, v in notes.items()}
    run_block = copy.deepcopy(notes["run"])
    if env:
        run_block["environment"] = env
    res = {"schema": "paper2repro/results/v1", "paper": notes["paper"], "run": run_block,
           "session": notes["session"], "skill": notes["skill"], "items": []}
    stale = []
    for it in notes["items"]:
        it = copy.deepcopy(it)
        sets = it.pop("assumptions_from", [])
        if sets:
            it["assumptions"] = [a for s in sets for a in notes["assumption_sets"][s]] + it.get("assumptions", [])
        shared = it.pop("cause_from", None)
        own = it.pop("cause_summary", None)
        if shared:
            it["cause"] = copy.deepcopy(notes["cause_sets"][shared])
            if own:
                it["cause"]["summary"] = own
        expect = it.pop("expect_misses", None)
        src = it.pop("fields_from", None)
        if src:
            fields = [{k: fl[k] for k in fl if k in FIELD_KEYS} for fl in get(run, src)["fields"]]
            it["values"] = {"fields": fields, "tolerance": {"printed": True}}
            misses = sum(not matches(fl) for fl in fields)
            if misses != (expect or 0):
                stale.append(f"{it['id']}: {misses} fields miss, notes expect {expect or 0}")
        chk = it.pop("check_from", None)
        if chk:
            p = Path(run) / chk.partition(":")[0]
            d = get(run, chk) if p.exists() else {"passed": False, "detail": f"{chk} not written"}
            it["check"] = {"passed": bool(d["passed"]), "detail": d.get("detail", "")}
        res["items"].append(it)
    computed = json.load(open(Path(run) / "claims.json"))
    res["claims"] = []
    for c in notes["claims"]:
        c = dict(c)
        c["result"] = computed[c["id"]]["result"]
        c["test"] = c["test"] + " Ours: " + computed[c["id"]]["test_detail"] + "."
        res["claims"].append(c)
    if set(computed) != {c["id"] for c in notes["claims"]}:
        stale.append("claims.json and the notes list different claims")
    if stale:
        print("results_notes.json no longer matches the run:\n  " + "\n  ".join(stale), file=sys.stderr)
        sys.exit(1)
    with open(out, "w") as fh:
        json.dump(res, fh, indent=1)
        fh.write("\n")
    r = subprocess.run([sys.executable, str(HERE / "check_results.py"), out, "--write"])
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
