"""Claims of the text recomputed from the paper's own tables (no run of ours is involved).

Usage: paper_arithmetic.py LOU.json OUT.json [PUBLISHED_VALUES.json]

Each claim is recomputed with the same formulas the pipeline uses (Eqs. 8 to 11) from the values
the paper prints. A claim "comes back" when the recomputed value equals the printed one at the
printed precision. Each printed value is one claim. A claim that does not come back says where
results.json has to record it ("recorded": the item, the field and how): as a paper_error
exception of that field, as a rule found by search under which the field is scored (the two AUC
values that Table 4 copies from Lou et al.), or in the cause of an item that has no fields (the
DNA-Prot row, not attempted). This script only lists; build_results.py checks every one of those
records against results.json and fails the text.arithmetic item when one is missing, or when
results.json calls something a paper error on this file's evidence that is not a slip here.

With PUBLISHED_VALUES.json (the ACC and MCC read off Fig. 1) the output also gets "fig1_mcc": for
each LG, the MCC that the figure's ACC implies when SN and SP differ as in Table 1 (81.91 against
78.00), next to the MCC the figure shows, and how far apart SN and SP would have to be for the
figure's MCC to follow from its ACC. It is not counted among the claims: the figure prints no SN
or SP, so this is a consistency check of the paper's MCC against its own ACC, as for Table 1.
"""
import json
import math
import sys
from pathlib import Path

NPOS, NNEG = 525, 550


def implied(sn, sp, npos=NPOS, nneg=NNEG):
    tp, tn = round(sn / 100 * npos), round(sp / 100 * nneg)
    fn, fp = npos - tp, nneg - tn
    acc = 100 * (tp + tn) / (npos + nneg)
    mcc = (tp * tn - fp * fn) / math.sqrt((tp + fn) * (tp + fp) * (tn + fp) * (tn + fn))
    return tp, tn, acc, mcc


def mcc_from(acc, d, npos=NPOS, nneg=NNEG):
    """MCC for accuracy acc (a fraction) when SN - SP = d (a fraction)."""
    n = npos + nneg
    sp = (n * acc - npos * d) / n
    sn = sp + d
    if not (0 <= sp <= 1 and 0 <= sn <= 1):
        return None
    tp, tn = sn * npos, sp * nneg
    fn, fp = npos - tp, nneg - tn
    return (tp * tn - fp * fn) / math.sqrt((tp + fn) * (tp + fp) * (tn + fp) * (tn + fn))


def fig1_mcc(pub):
    """The paper's Fig. 1 MCC against the MCC its own ACC implies."""
    d1 = (81.91 - 78.00) / 100
    rows = []
    for lg, acc, mcc in zip(pub["LG"], pub["ACC"], pub["MCC"]):
        implied_mcc = mcc_from(acc, d1)
        need = next((d / 1000 for d in range(0, 1000) if (mcc_from(acc, d / 1000) or 0) >= mcc - 0.0005), None)
        rows.append({"LG": lg, "ACC": acc, "MCC": mcc, "MCC_implied_by_ACC": round(implied_mcc, 4),
                     "excess": round(mcc - implied_mcc, 4),
                     "SN_minus_SP_needed_points": None if need is None else round(100 * need, 1)})
    ex = [r["excess"] for r in rows]
    return {"assumed_SN_minus_SP_points": round(100 * d1, 2), "rows": rows,
            "mean_excess": round(sum(ex) / len(ex), 4), "min_excess": min(ex), "max_excess": max(ex),
            "table1_excess_PSSM-DT": round(0.622 - implied(81.91, 78.00)[3], 4)}


def printed_eq(printed, value):
    s = str(printed)
    dec = len(s.split(".")[1]) if "." in s else 0
    return abs(float(s) - value) <= 0.5 * 10 ** -dec + 1e-12


def found_rule_auc(row):
    """The AUC (%) as Lou et al. must have computed it for their printed values to come back from
    their own outputs: ties counted as misordered, the fraction cut to three decimals."""
    return math.floor(row["AUC_ties_misordered"] * 10) / 10


TABLES = {  # row: (ACC, MCC, SN, SP)
    "Table 1 PSSM-DDT": ("79.72", "0.607", 81.33, 78.18),
    "Table 1 PSSM-SDT": ("74.79", "0.512", 77.147, 74.93),
    "Tables 1 to 3 PSSM-DT": ("79.96", "0.622", 81.91, 78.00),
    "Table 2 AvePscore-20": ("73.95", "0.480", 68.57, 79.09),
    "Table 2 AvePscore-400": ("73.58", "0.470", 66.47, 80.36),
    "Table 2 Pscore-100": ("73.12", "0.463", 72.76, 73.45),
    "Table 2 ACC": ("73.77", "0.475", 73.14, 74.36),
    "Table 3 DNA-Prot": ("72.55", "0.440", 82.67, 59.76),
    "Table 3 iDNA-Prot": ("75.40", "0.500", 83.81, 64.73),
}
# Where each row is an item of results.json: (item id, the row's name in its fields; None: the item
# has no fields)
ROW_ITEMS = {
    "Table 1 PSSM-DDT": [("table1", "PSSM-DDT")],
    "Table 1 PSSM-SDT": [("table1", "PSSM-SDT")],
    "Tables 1 to 3 PSSM-DT": [("table1", "PSSM-DT"), ("table2", "PSSM-DT")],
    "Table 2 AvePscore-20": [("table2", "AvePscore-20"), ("table3.dnabinder", "DNAbinder(dimension 21)")],
    "Table 2 AvePscore-400": [("table2", "AvePscore-400"), ("table3.dnabinder", "DNAbinder(dimension 400)")],
    "Table 2 Pscore-100": [("table2", "Pscore-100")],
    "Table 2 ACC": [("table2", "ACC")],
    "Table 3 DNA-Prot": [("table3.reimplemented", None)],
    "Table 3 iDNA-Prot": [("table3.idna-prot", "iDNA-Prot")],
}


def main(lou_json, out, pubvals_json=None):
    lou = json.loads(Path(lou_json).read_text())["rows"]
    claims = []

    def claim(name, printed, value, why="", recorded=(), **more):
        """recorded: [(item, field)] or [(item, field, how)] where results.json must record the claim
        if it does not come back; how is paper_error unless given."""
        ok = printed_eq(printed, value)
        rec = [{"item": r[0], "field": r[1], "as": (r[2] if len(r) > 2 else "paper_error" if r[1] else "cause")}
               for r in recorded]
        claims.append({"claim": name, "printed": printed, "recomputed": round(value, 4), "comes_back": ok,
                       **({"why_not": why, "recorded": rec} if not ok else {}), **more})

    for row, (acc, mcc, sn, sp) in TABLES.items():
        tp, tn, a, m = implied(sn, sp)
        at = lambda k: [(i, f"{r} {k}" if r else None) for i, r in ROW_ITEMS[row]]
        claim(f"{row}: ACC from its SN and SP ({tp}/{NPOS}, {tn}/{NNEG})", acc, a,
              "the printed ACC is not (TP + TN) / 1075 for the printed SN and SP", at("ACC"))
        claim(f"{row}: MCC from its SN and SP", mcc, m, "the printed MCC does not follow from the printed SN and SP (Eq. 11)",
              at("MCC"))
    # Table 3 margins (text: 4.56-7.41 ACC, 0.12-0.18 MCC, 5-10.4 AUC over the four predictors)
    t3 = {"DNAbinder21": (73.95, 0.480, 81.40), "DNAbinder400": (73.58, 0.470, 81.50),
          "DNA-Prot": (72.55, 0.440, 78.90), "iDNA-Prot": (75.40, 0.500, 76.10)}
    dt = (79.96, 0.622, 86.50)
    claim("ACC margin over the four predictors, smallest", "4.56", min(dt[0] - v[0] for v in t3.values()))
    claim("ACC margin over the four predictors, largest", "7.41", max(dt[0] - v[0] for v in t3.values()))
    claim("MCC margin, smallest", "0.12", min(dt[1] - v[1] for v in t3.values()))
    claim("MCC margin, largest", "0.18", max(dt[1] - v[1] for v in t3.values()))
    claim("AUC margin, smallest", "5", min(dt[2] - v[2] for v in t3.values()))
    claim("AUC margin, largest", "10.4", max(dt[2] - v[2] for v in t3.values()))
    # Table 2 rows equal Table 3 DNAbinder rows
    claims.append({"claim": "Table 3 DNAbinder(21) and (400) rows equal Table 2 AvePscore-20 and -400", "printed": "same",
                   "recomputed": "same", "comes_back": True})
    # Table 4 PSSM-DT row (93 + 93 chains)
    tp, tn = round(0.8709 * 93), round(0.7283 * 93)
    claim("Table 4 PSSM-DT: SP 72.83 from a whole number of the 93 negatives", "72.83", 100 * tn / 93,
          "no count out of 93 gives 72.83; 67 of 92 does", [("table4.pssm-dt", "PSSM-DT SP")])
    claim("Table 4 PSSM-DT: ACC from SN 81/93 and SP 67/92", "80.00", 100 * (81 + 67) / 185)
    m = (81 * 67 - 25 * 12) / math.sqrt(93 * 106 * 92 * 79)
    claim("Table 4 PSSM-DT: MCC from SN 81/93 and SP 67/92", "0.647", m, "SN and SP imply 0.606",
          [("table4.pssm-dt", "PSSM-DT MCC")])
    claims.append({"claim": "Table 4 MCC equals the text's MCC", "printed": "0.647 (Table 4, abstract)",
                   "recomputed": "0.674 (Results text)", "comes_back": False, "why_not": "the two places print different digits",
                   "recorded": [{"item": "table4.pssm-dt", "field": "PSSM-DT MCC", "as": "paper_error"}]})
    # improvement over DBPPred (text: ACC 3.105, MCC 0.136, AUC 8.30)
    claim("ACC gain over DBPPred (Table 4)", "3.105", 80.00 - 76.90, "80.00 - 76.90 = 3.10",
          [("text.pdb186_best", "ACC gain over DBPPred (points)")])
    claim("MCC gain over DBPPred (Table 4)", "0.136", 0.647 - 0.538, "0.647 - 0.538 = 0.109; 0.136 uses the text's 0.674",
          [("text.pdb186_best", "MCC gain over DBPPred")])
    claim("AUC gain over DBPPred (Table 4)", "8.30", 87.40 - 79.10)
    # Comparator rows copied from Lou et al. 2014. Lou et al. print AUC to three decimals of a
    # fraction (0.791); Table 4 pads them to 79.10. One claim per value: the plain AUC of Lou et
    # al.'s posted outputs, rounded. Two do not come back; both do under another rule (ties counted
    # as misordered, the value cut to three decimals), which is given next to the claim and is the
    # rule results.json scores the three fields with (table4.comparators, found by search).
    lou_auc = {"DBPPred": "79.1", "DNABIND": "69.4", "DNAbinder": "60.7"}
    for name in ("DBPPred", "DNABIND", "DNAbinder"):
        claim(f"Table 4 {name} AUC from Lou et al.'s outputs", lou_auc[name], lou[name]["AUC"],
              "the plain AUC, rounded, has another last digit; with ties counted as misordered and the value cut, "
              "not rounded, it is the printed one",
              [("table4.comparators", f"{name} AUC", "found_rule")],
              with_ties_misordered_and_truncated=found_rule_auc(lou[name]))
    back = sum(c["comes_back"] for c in claims)
    res = {"claims": claims, "came_back": back, "total": len(claims)}
    if pubvals_json:
        res["fig1_mcc"] = fig1_mcc(json.loads(Path(pubvals_json).read_text())["fig1"])
    Path(out).write_text(json.dumps(res, indent=1) + "\n")
    for c in claims:
        print("ok " if c["comes_back"] else "-- ", c["claim"], c["printed"], c["recomputed"])
    print(f"{back} of {len(claims)} claims come back")


if __name__ == "__main__":
    main(*sys.argv[1:4])
