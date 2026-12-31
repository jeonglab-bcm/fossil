"""Recount the paper's own published tables: the supplement's matrices, Table S2 (the predicted
interactions) and Table S3 (predictions in drug combinations). Nothing here is our run.

usage: supplement.py DATA OUT.json

DATA holds the nine matrices of Supplementary File S1, msb201226-s2.txt (Table S2) and msb201226-s3.xls
(Table S3). Writes the counts, and the arithmetic checks of the statements the paper makes about them.
"""
import collections
import json
import math
import os
import re
import sys

import numpy as np
import xlrd

from common import KINDS

data, out = sys.argv[1], sys.argv[2]
res = {}

# --- Supplementary File S1: the gold standards -------------------------------------------------------------
gold = {}
for kind, fname in KINDS.items():
    k = np.loadtxt(os.path.join(data, fname)) != 0
    gold[kind] = {"interactions": int(np.triu(k, 1).sum()), "drugs": int(k.any(axis=0).sum()), "matrix_drugs": int(k.shape[0]),
                  "pairs_not_known": int(k.shape[0] * (k.shape[0] - 1) // 2 - np.triu(k, 1).sum())}
both = (np.loadtxt(os.path.join(data, KINDS["CRD"])) != 0) & (np.loadtxt(os.path.join(data, KINDS["NCRD"])) != 0)
gold["pairs_in_both"] = int(np.triu(both, 1).sum())
res["gold"] = gold

# --- Table S2 -----------------------------------------------------------------------------------------------
lines = open(os.path.join(data, "msb201226-s2.txt"), encoding="latin-1").read().split("\n")
start = {l.split("\t")[0].strip(): i for i, l in enumerate(lines) if l.startswith("Predicted ")}
blocks = {"CRD": lines[start["Predicted CRDs"] + 2:start["Predicted NCRDs"]], "NCRD": lines[start["Predicted NCRDs"] + 2:]}
s2 = {}
REC = {"Contraindicate": "Contraindicate", "Generally avoid": "Generally avoid", "Monitor": "Monitor", "-": "none"}
for kind, block in blocks.items():
    rows = [l.split("\t") for l in block if l.strip()]
    recs = collections.Counter(r[3].strip() for r in rows)
    n = len(rows)
    adjust = {k: v for k, v in recs.items() if k not in REC}
    n_adjust = sum(adjust.values())
    e = {"rows": n, "drugs": len({r[0] for r in rows} | {r[1] for r in rows}), "min_score": min(float(r[2]) for r in rows),
         "max_score": max(float(r[2]) for r in rows), "recommendations": dict(recs.most_common()),
         "percent": {"Contraindicate": 100 * recs["Contraindicate"] / n, "Generally avoid": 100 * recs["Generally avoid"] / n,
                     "Adjust dosage": 100 * n_adjust / n, "Monitor": 100 * recs["Monitor"] / n,
                     "with a recommendation": 100 * (n - recs["-"]) / n},
         "adjust_dosage_rows": n_adjust,
         "percent_of_adjust": {k: 100 * sum(v for name, v in adjust.items() if k in name) / n_adjust
                               for k in ("Decrease Dosage", "Increase Dosage Interval", "Limit Dosage")}}
    # "Increase Dosage" without "Interval"
    e["percent_of_adjust"]["Increase Dosage"] = 100 * sum(v for name, v in adjust.items() if re.search(r"Increase Dosage(?! Interval)", name)) / n_adjust
    if kind == "CRD":
        cyps = [[c for c in re.split(r"[\",\s]+", r[4]) if c.startswith("CYP")] for r in rows]
        count = collections.Counter(c for cs in cyps for c in cs)
        e["cyp"] = {"percent_with_cyp": 100 * sum(1 for cs in cyps if cs) / n,
                    "percent_more_than_one_of_all": 100 * sum(1 for cs in cyps if len(cs) > 1) / n,
                    "percent_more_than_one_of_those_with_cyp": 100 * sum(1 for cs in cyps if len(cs) > 1) / sum(1 for cs in cyps if cs),
                    "percent_by_cyp": {c: 100 * v / n for c, v in count.most_common()}}
    s2[kind] = e
    s2[kind]["pairs"] = {(r[0].strip(), r[1].strip()): float(r[2]) for r in rows}
res["tableS2"] = {k: {a: b for a, b in v.items() if a != "pairs"} for k, v in s2.items()}

# --- Table S3 -----------------------------------------------------------------------------------------------
sheet = xlrd.open_workbook(os.path.join(data, "msb201226-s3.xls")).sheet_by_index(0)
s3 = {"CRD": [], "NCRD": []}
kind = None
for r in range(sheet.nrows):
    row = sheet.row_values(r)
    if str(row[0]).startswith("Predicted CRDs"):
        kind = "CRD"
    elif str(row[0]).startswith("Predicted NCRDs"):
        kind = "NCRD"
    elif kind and isinstance(row[3], float):
        s3[kind].append({"drugs": [row[1].strip(), row[2].strip()], "score": row[3], "recommendation": row[4].strip()})
in_s2 = {}
for kind, rows in s3.items():
    hit = 0
    for row in rows:
        a, b = row["drugs"]
        sc = s2[kind]["pairs"].get((a, b), s2[kind]["pairs"].get((b, a)))
        hit += sc is not None and abs(sc - row["score"]) < 0.0006
    in_s2[kind] = hit
res["tableS3"] = {"CRD": len(s3["CRD"]), "NCRD": len(s3["NCRD"]),
                  "NCRD_generally_avoid": sorted(" + ".join(r["drugs"]) for r in s3["NCRD"] if r["recommendation"] == "Generally avoid"),
                  "rows_found_in_tableS2_with_the_same_score": in_s2}

# --- Arithmetic checks: each statement recomputed from the paper's own numbers ------------------------------
checks = []


def check(claim, expected, computed):
    checks.append({"claim": claim, "expected": expected, "computed": computed, "ok": expected == computed})


check("74,104 DDIs = 10,106 CRDs + 18,261 PCRDs + 45,737 NCRDs (Results)", 74104, 10106 + 18261 + 45737)
check("5,039 CRDs in the supplement's CRD matrix (Results)", 5039, gold["CRD"]["interactions"])
check("spanning 352 drugs", 352, gold["CRD"]["drugs"])
check("20,452 NCRDs in the supplement's NCRD matrix (Results)", 20452, gold["NCRD"]["interactions"])
check("spanning 671 drugs", 671, gold["NCRD"]["drugs"])
check("807 drugs (Results; the matrices are 807 x 807)", 807, gold["CRD"]["matrix_drugs"])
check("320,182 pairs scored for CRDs = C(807, 2) - 5,039 (Methods)", 320182, math.comb(807, 2) - 5039)
check("304,769 pairs scored for NCRDs = C(807, 2) - 20,452 (Methods)", 304769, math.comb(807, 2) - 20452)
check("11,445 novel predicted CRDs = rows of Table S2 (Results)", 11445, s2["CRD"]["rows"])
check("18,601 novel predicted NCRDs = rows of Table S2 (Results)", 18601, s2["NCRD"]["rows"])
check("3 novel predicted CRDs in drug combinations = rows of Table S3 (Results)", 3, len(s3["CRD"]))
check("12 novel predicted NCRDs in drug combinations = rows of Table S3 (Results)", 12, len(s3["NCRD"]))
check("two predicted NCRDs in drug combinations are 'generally avoid' (Results; Table S3)", 2, len(res["tableS3"]["NCRD_generally_avoid"]))
check("53% of drug events = 41% known + 12% predicted (Abstract)", 53, 41 + 12)
check("41% known = 6% CRDs + 15% NCRDs + 20% PCRDs (Results)", 41, 6 + 15 + 20)
check("12% predicted = 4% CRDs + 8% NCRDs (Results)", 12, 4 + 8)
check("99% of the CRD predictions have a CYP (Results; Table S2 rows with a CYP, %)", 99, round(s2["CRD"]["cyp"]["percent_with_cyp"]))
check("18% of them have more than one CYP (Results; Table S2 rows with two or more CYPs, %)", 18,
      round(s2["CRD"]["cyp"]["percent_more_than_one_of_all"]))
res["arithmetic"] = {"checks": checks, "came_back": sum(c["ok"] for c in checks), "of": len(checks)}

with open(out, "w") as f:
    json.dump(res, f, indent=1)
    f.write("\n")
print(json.dumps(res["tableS2"], indent=1), file=sys.stderr)
print(res["arithmetic"]["came_back"], "of", res["arithmetic"]["of"], [c for c in checks if not c["ok"]], file=sys.stderr)
