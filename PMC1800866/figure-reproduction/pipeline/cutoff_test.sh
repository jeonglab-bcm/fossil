#!/usr/bin/env bash
# The cutoff test of Table 1's cause (run outside the pipeline; output committed in output/cutoff_test/):
# fetch today's mmCIF of the 292 entries of the 296 zinc chains of Additional file 1, find the zinc
# ligands at 3.0 A (the paper's cutoff), 3.2 A and 3.5 A, and count Table 1 at each.
# Usage: cutoff_test.sh SUPPLEMENT_DIR WORK_DIR OUT_JSON   (SUPPLEMENT_DIR: Additional file 1's SVM_evaluation_data)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
sup=$1; work=$2; out=$3
mkdir -p "$work/sup" "$work/cif"
python3 - "$sup" "$work" <<'PY'
import sys
from pathlib import Path
src, work = Path(sys.argv[1]), Path(sys.argv[2])
zinc = {l.split()[1] for f in src.glob("C*_*") for l in open(f) if l.split()[0] == "1"}
for f in sorted(src.glob("C*_*")):
    (work / "sup" / f.name).write_text("".join(l for l in open(f) if l.split()[1] in zinc))
(work / "ids.txt").write_text("\n".join(sorted({c[:4] for c in zinc})) + "\n")
PY
bash "$here/fetch_structures.sh" "$work/ids.txt" "$work/cif"
for c in 3.0 3.2 3.5; do
  python3 "$here/parse_structures.py" "$work/sup" "$work/cif" "$work/struct$c" "$c"
  python3 "$here/analyze_sites.py" "$sup" "$work/struct$c" "$work/sites$c" > /dev/null
done
python3 - "$work" "$here/params/published_tables.json" "$out" <<'PY'
import json, sys
from pathlib import Path
work, paper, out = Path(sys.argv[1]), json.load(open(sys.argv[2]))["table1"], Path(sys.argv[3])
res = {"paper": paper, "by_cutoff": {}}
for c in ("3.0", "3.2", "3.5"):
    t = json.load(open(work / f"sites{c}" / "tables.json"))["table1"]
    flat = lambda d: {f"{k} {kk}": v for k, x in d.items() if k != "multiple_types" for kk, v in x.items()} | {f"multiple {k}": v for k, v in d["multiple_types"].items()}
    ours, pub = flat(t), flat(paper)
    res["by_cutoff"][c] = {"table1": t, "values_equal": sum(int(pub[k]) == ours[k] for k in pub), "values": len(pub),
                           "multiple_types_equal": sum(int(paper["multiple_types"][k]) == v for k, v in t["multiple_types"].items())}
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(res, indent=1) + "\n")
print(json.dumps({c: (v["values_equal"], v["multiple_types_equal"], v["table1"]["Any"], v["table1"]["Zn4"], v["table1"]["Zn3"]) for c, v in res["by_cutoff"].items()}))
PY
