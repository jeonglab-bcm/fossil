"""Merge the run's numbers with the hand-written notes into results.json, then compute verdicts.

Usage: build_results.py RUN_DIR FIGURES_DIR SENSITIVITY.json REMOVED.tsv PACKAGE.json NOTES.json OUT.json

NOTES.json holds what a person writes: the paper block, the inputs, and per item its label, kind,
source, the paper's printed values (expected), assumptions and cause, and the paper's conclusions
("claims") with the test of each. Everything observed is read here from the run's outputs;
check_results.py --write then sets every verdict and the summary.

Computed here, not typed:
* Fig. 1's fields carry the values of our five 5-fold splits as their noise band.
* Every figure item with a picture of ours gets its layout from figures/scores.json.
* A ROC curve whose pixel score beats its wrong-input control but not its near misses cannot be
  placed by pixels (a near miss moved towards the published curve scores higher). Its verdict then
  comes from data units: the published true positive rate read off the figure against ours at set
  false positive rates (scores.json, tpr_gap), a field matching within 1 point, the size of the
  near miss. The pixel scores and controls stay in the item.
* The result of each claim (holds, partly or fails) from the test coded in CLAIM_TESTS, and for the
  claims that rest on an order (c2, c3, c4) the margins behind it, as the claim's "detail".
* text.arithmetic: run/arithmetic.json lists the statements of the paper that do not follow from its
  own tables and where each has to be recorded here. The check passes only when every one of them
  is recorded as it says (a paper_error exception of the named field; a found_by_search assumption
  under which the field matches; or a cause that cites arithmetic.json, for an item without
  fields), and when no paper_error exception cites arithmetic.json without a slip listed there.
* Table 4's three AUC values of earlier predictors are scored with the rule found by search
  (paper_arithmetic.found_rule_auc), not with the plain AUC.
"""
import json
import subprocess
import sys
from pathlib import Path

from paper_arithmetic import found_rule_auc

HERE = Path(__file__).resolve().parent


def j(path):
    return json.loads(Path(path).read_text())


def yes(b):
    return "yes" if b else "no"


def pct(v):
    return round(float(v), 2)


TPR_TOLERANCE = 1.0  # points of true positive rate: the near-miss controls move a curve by this much
READING = {"what": "Published true positive rate read off the figure at set false positive rates: the median "
                   "of the curve's pixels in a column 1.2 points wide (figures.py, tpr_gaps)",
           "source": "read_from_figure",
           "sensitivity": "The PSSM-DT curve is drawn in both Fig. 3 and Fig. 4; the two readings differ by at "
                          "most 0.9 points. On the staircase curves of Fig. 5, where ours are the paper's own "
                          "data, the reading is off by up to 3.0 points, so it is not used there."}


def pixel_reading(s):
    """What the pixel score alone says (the rule of check_results.py): differs, inconclusive, or scored."""
    score = min(s["published_near_ours"], s["ours_near_published"])
    wrong = [c["score"] for c in s["controls"] if c["kind"] == "wrong_input"]
    near = [c["score"] for c in s["controls"] if c["kind"] == "near_miss"]
    if wrong and score <= max(wrong):
        return "differs"
    if near and score <= max(near):
        return "inconclusive"
    return "scored"


def first(metric, ours, others):
    return all(ours[metric] > o[metric] for o in others)


def arithmetic_record(ar, items):
    """Is every statement of the paper that does not follow from its own tables recorded in
    results.json where run/arithmetic.json says, and nothing else called a paper error on its
    evidence? Returns (passed, the problems found, how many records were checked)."""
    by = {i["id"]: i for i in items}
    problems, pointed, checked = [], set(), 0
    for c in ar["claims"]:
        if c["comes_back"]:
            continue
        if not c.get("recorded"):
            problems.append(f"'{c['claim']}' does not come back and names no item")
        for r in c.get("recorded", []):
            checked += 1
            it = by.get(r["item"])
            if it is None:
                problems.append(f"'{c['claim']}': no item {r['item']}")
                continue
            vals = it.get("values") or {}
            if r["as"] == "paper_error":
                pointed.add((r["item"], r["field"]))
                if not any(e.get("field") == r["field"] and e.get("category") == "paper_error" for e in vals.get("exceptions", [])):
                    problems.append(f"'{c['claim']}': {r['item']} has no paper_error exception for {r['field']}")
            elif r["as"] == "found_rule":
                f = next((f for f in vals.get("fields", []) if f["name"] == r["field"]), None)
                searched = any(a.get("source") == "found_by_search" for a in it.get("assumptions", []))
                tol = ((f or {}).get("tolerance") or {}).get("abs", 0.0)
                if f is None or not searched or abs(float(f["expected"]) - float(f["observed"])) > tol + 1e-9:
                    problems.append(f"'{c['claim']}': {r['item']} does not score {r['field']} under a rule found by search")
            elif r["as"] == "cause":
                if not any("arithmetic.json" in e for e in (it.get("cause") or {}).get("evidence", [])):
                    problems.append(f"'{c['claim']}': the cause of {r['item']} does not cite arithmetic.json")
    for it in items:
        for e in (it.get("values") or {}).get("exceptions", []):
            if e.get("category") == "paper_error" and "arithmetic.json" in e.get("evidence", "") \
                    and (it["id"], e["field"]) not in pointed:
                problems.append(f"{it['id']}: {e['field']} is called a paper error on arithmetic.json, which lists no such slip")
    return not problems, problems, checked


def main(run, figs, sens_path, removed_path, pkg_path, notes_path, out):
    run, figs = Path(run), Path(figs)
    notes = j(notes_path)
    bench = j(run / "benchmark.json")["encodings"]
    lg = j(run / "lg_sweep.json")
    ind = j(run / "independent.json")
    w = j(run / "weights.json")
    lou = j(run / "lou.json")["rows"]
    akh = j(run / "akh.json")
    ds = j(run / "datasets.json")
    defn = j(run / "definition_check.json")
    scores = j(figs / "scores.json")
    pkg = j(pkg_path)
    sens = j(sens_path)
    idna = j(run / "idna_prot.json")
    jk = {e: bench[e]["jackknife"] for e in bench}
    obs = {}

    # ---- data
    obs["data.datasets"] = [
        {"name": "benchmark DNA-binding chains", "observed": ds["benchmark"]["positives"]},
        {"name": "benchmark non-binding chains", "observed": ds["benchmark"]["negatives"]},
        {"name": "PDB186 DNA-binding chains", "observed": ds["pdb186"]["positives"]},
        {"name": "PDB186 non-binding chains", "observed": ds["pdb186"]["negatives"]},
    ]
    # ---- Fig. 1
    f1 = []
    for r in lg:  # the five 5-fold splits of each LG are the noise band of its two values
        f1.append({"name": f"ACC at LG {r['LG']}", "observed": r["ACC"], "noise": {"runs": r["ACC_seeds"]}})
        f1.append({"name": f"MCC at LG {r['LG']}", "observed": r["MCC"], "noise": {"runs": r["MCC_seeds"]}})
    obs["fig1"] = f1
    best_acc = max(lg, key=lambda r: r["ACC"])["LG"]
    best_mcc = max(lg, key=lambda r: r["MCC"])["LG"]
    obs["text.lg_best"] = [{"name": "LG with the highest ACC", "observed": str(best_acc)},
                           {"name": "LG with the highest MCC", "observed": str(best_mcc)}]
    # ---- Tables 1 to 3
    for item, rows in (("table1", ["PSSM-DDT", "PSSM-SDT", "PSSM-DT"]),
                       ("table2", ["AvePscore-20", "AvePscore-400", "Pscore-100", "ACC", "PSSM-DT"])):
        obs[item] = [{"name": f"{r} {k}", "observed": (round(jk[r][k], 3) if k == "MCC" else pct(jk[r][k]))}
                     for r in rows for k in ("ACC", "MCC", "SN", "SP", "AUC")]
    obs["table3.dnabinder"] = [{"name": f"{lab} {k}", "observed": (round(jk[r][k], 3) if k == "MCC" else pct(jk[r][k]))}
                               for lab, r in (("DNAbinder(dimension 21)", "AvePscore-20"),
                                              ("DNAbinder(dimension 400)", "AvePscore-400"))
                               for k in ("ACC", "MCC", "SN", "SP", "AUC")]
    ij = idna["jackknife"]
    obs["table3.idna-prot"] = [{"name": f"iDNA-Prot {k}", "observed": (round(ij[k], 3) if k == "MCC" else pct(ij[k]))}
                               for k in ("ACC", "MCC", "SN", "SP", "AUC")]
    # The margins the text prints for Table 3, each against the predictor it is taken over in the
    # paper's table. The largest ACC and MCC margins (7.41, 0.18) are over DNA-Prot, not rebuilt.
    rebuilt = [jk["AvePscore-20"], jk["AvePscore-400"], ij]
    dt = jk["PSSM-DT"]
    obs["text.table3_margins"] = [
        {"name": "ACC gain over iDNA-Prot, the smallest of the four (points)", "observed": pct(dt["ACC"] - ij["ACC"])},
        {"name": "MCC gain over iDNA-Prot, the smallest of the four", "observed": round(dt["MCC"] - ij["MCC"], 2)},
        {"name": "AUC gain over DNAbinder(dimension 400), the smallest of the four (points)",
         "observed": round(dt["AUC"] - jk["AvePscore-400"]["AUC"], 1)},
        {"name": "AUC gain over iDNA-Prot, the largest of the four (points)", "observed": round(dt["AUC"] - ij["AUC"], 1)},
        {"name": "PSSM-DT ACC above DNAbinder(dimension 21), DNAbinder(dimension 400) and iDNA-Prot",
         "observed": "yes" if first("ACC", dt, rebuilt) else "no"},
        {"name": "PSSM-DT MCC above DNAbinder(dimension 21), DNAbinder(dimension 400) and iDNA-Prot",
         "observed": "yes" if first("MCC", dt, rebuilt) else "no"},
        {"name": "PSSM-DT AUC above DNAbinder(dimension 21), DNAbinder(dimension 400) and iDNA-Prot",
         "observed": "yes" if first("AUC", dt, rebuilt) else "no"},
    ]
    obs["table4.idna-prot-auc"] = [{"name": "iDNA-Prot AUC on PDB186", "observed": pct(idna["pdb186"]["AUC"])}]
    # ---- Table 4
    t4 = []
    for name, lab in (("iDNA-Prot", "iDNA-Prot"), ("DNA-Prot", "DNA-Prot"), ("DNAbinder", "DNAbinder"),
                      ("DNABIND", "DNABIND"), ("DBD-Threader", "DNA-Threader"), ("DBPPred", "DBPPred")):
        for k in ("ACC", "MCC", "SN", "SP", "AUC"):
            if k == "AUC" and k in lou[name]:  # as Lou et al. must have computed it (found by search)
                t4.append({"name": f"{lab} {k}", "observed": found_rule_auc(lou[name])})
            elif k in lou[name]:
                t4.append({"name": f"{lab} {k}", "observed": round(lou[name][k], 4)})
    obs["table4.comparators"] = t4
    p186 = ind["pdb186"]
    obs["table4.pssm-dt"] = [{"name": f"PSSM-DT {k}", "observed": (round(p186[k], 3) if k == "MCC" else pct(p186[k]))}
                             for k in ("ACC", "MCC", "SN", "SP", "AUC")]
    # ---- claims
    four = ["AvePscore-20", "AvePscore-400", "Pscore-100", "ACC"]
    obs["text.encodings_beaten"] = [
        {"name": f"PSSM-DT {k} above all four other encodings", "observed": yes(all(jk["PSSM-DT"][k] > jk[e][k] for e in four))}
        for k in ("ACC", "MCC", "AUC")] + [
        {"name": "ACC gain over the best other encoding (points; from Table 2, 79.96 - 73.95, not printed in the text)",
         "observed": pct(jk["PSSM-DT"]["ACC"] - max(jk[e]["ACC"] for e in four))},
        {"name": "AUC gain over the best other encoding (points; from Table 2, 86.50 - 81.90, not printed in the text)",
         "observed": pct(jk["PSSM-DT"]["AUC"] - max(jk[e]["AUC"] for e in four))},
        {"name": "PSSM-DT ACC above PSSM-DDT and PSSM-SDT", "observed": yes(jk["PSSM-DT"]["ACC"] > max(jk["PSSM-DDT"]["ACC"], jk["PSSM-SDT"]["ACC"]))},
    ]
    others = {n: dict(lou[n]) for n in ("iDNA-Prot", "DNA-Prot", "DNAbinder", "DNABIND", "DBD-Threader", "DBPPred")}
    # Lou et al. give no AUC for iDNA-Prot; ours is rebuilt (table4.idna-prot-auc) and joins the test of c5
    others_c5 = dict(others, **{"iDNA-Prot": dict(others["iDNA-Prot"], AUC=idna["pdb186"]["AUC"])})
    obs["text.pdb186_best"] = [
        {"name": "PSSM-DT ACC above the six other predictors", "observed": yes(all(p186["ACC"] > r["ACC"] for r in others.values()))},
        {"name": "PSSM-DT MCC above the six other predictors", "observed": yes(all(p186["MCC"] > r["MCC"] for r in others.values()))},
        {"name": "PSSM-DT AUC above DBPPred, DNAbinder and DNABIND", "observed": yes(all(p186["AUC"] > r["AUC"] for r in others.values() if "AUC" in r))},
        {"name": "ACC gain over DBPPred (points)", "observed": round(p186["ACC"] - lou["DBPPred"]["ACC"], 3)},
        {"name": "MCC gain over DBPPred", "observed": round(p186["MCC"] - lou["DBPPred"]["MCC"], 3)},
        {"name": "AUC gain over DBPPred (points)", "observed": pct(p186["AUC"] - lou["DBPPred"]["AUC"])},
    ]
    # ---- Fig. 2
    top4 = {a + b for a, b, _ in w["top_pairs"][:4]}
    obs["fig2.a"] = [{"name": f"({p[0]},{p[1]}) among the four pairs with the largest weight", "observed": yes(p in top4)}
                     for p in ("RR", "RP", "PR", "AR")]
    pw = w["paper_top4_by_lg"]
    def peak(p):  # the paper counts only positive descriptor weights
        if max(pw[p]) <= 0:
            return "none (no positive weight)"
        return str(1 + max(range(5), key=lambda l: pw[p][l]))
    obs["fig2.b"] = [{"name": "lg with the largest (R,R) weight", "observed": peak("RR")},
                     {"name": "lg with the largest (A,R) weight", "observed": peak("AR")}]
    occ = akh["occurrences"]
    def occurrence(pair, lgs):  # the text's lags are one short in places, so a pair is looked up at either
        return [o for o in occ if o["pair"] == pair and o["lg"] in lgs]
    bar = j(run / "published_values.json")["fig2"]["c_region"]["residues"]
    obs["fig2.c"] = [
        {"name": "occurrences of the four pairs (lg 1 to 5) on 1AKH chain A", "observed": str(len(occ))},
        {"name": "occurrences listed (pair and lg)", "observed": ", ".join(sorted(akh["descriptors"]))},
        {"name": "occurrences in the DNA-binding region (residues within 4.5 A of DNA, our definition)", "observed": str(akh["in_binding_region"])},
        {"name": "occurrences outside it", "observed": str(akh["outside_binding_region"])},
        {"name": "occurrences under the olive part of the published bar of Fig. 2C (residues read off the figure)",
         "observed": str(sum(bar[0] <= o["positions"][0] and o["positions"][1] <= bar[1] for o in occ))},
        {"name": "(R,R) with lg 1 is very close to the DNA (a heavy atom within 4.5 A)",
         "observed": yes(all(o["contacts_dna"] for o in occurrence("RR", (1,))))},
        {"name": "(P,R) with lg 3 is very close to the DNA (a heavy atom within 4.5 A; lg 3 or 4, the text's lags being one short)",
         "observed": yes(all(o["contacts_dna"] for o in occurrence("PR", (3, 4))))},
    ]
    # ---- the web-server example
    ex = ind["server_example"]
    obs["text.server_example"] = [{"name": "prediction for 1IGN chain B", "observed": ex["call"]}]

    # ---- the paper's conclusions: each test is computed here, on our run
    u90 = sens["uniref90"]["jackknife"]
    e90 = {e: sens["encodings"][e]["uniref90"] for e in four}
    M3 = ("ACC", "MCC", "AUC")

    def both(main_ok, u90_ok):  # first in the main run and with the other stand-in database
        return "holds" if main_ok and u90_ok else "partly" if main_ok or u90_ok else "fails"

    in_top4 = sum(p in top4 for p in ("RR", "RP", "PR", "AR"))
    h90 = {e: sens["table1_halves"]["uniref90"][e]["jackknife"] for e in ("PSSM-DDT", "PSSM-SDT")}

    def closest(ours, rows):  # PSSM-DT minus the other row with the highest ACC; negative: PSSM-DT is behind
        name = max(rows, key=lambda n: rows[n]["ACC"])
        o = rows[name]
        return (f"PSSM-DT minus {name}: {ours['ACC'] - o['ACC']:+.2f} ACC points ({ours['TP'] + ours['TN'] - o['TP'] - o['TN']:+d} "
                f"of {ours['TP'] + ours['TN'] + ours['FP'] + ours['FN']:,} chains), {ours['MCC'] - o['MCC']:+.4f} MCC, "
                f"{ours['AUC'] - o['AUC']:+.2f} AUC points")

    def margins(main_rows, u90_rows):
        return f"Margin over the best other row by ACC. Main run: {closest(jk['PSSM-DT'], main_rows)}. UniRef90 profiles: {closest(u90, u90_rows)}"

    CLAIM_DETAIL = {
        "c2": margins({e: jk[e] for e in ("PSSM-DDT", "PSSM-SDT")}, h90),
        "c3": margins({e: jk[e] for e in four}, e90),
        "c4": margins({"DNAbinder(dimension 21)": jk["AvePscore-20"], "DNAbinder(dimension 400)": jk["AvePscore-400"], "iDNA-Prot": ij},
                      {"DNAbinder(dimension 21)": e90["AvePscore-20"], "DNAbinder(dimension 400)": e90["AvePscore-400"], "iDNA-Prot": ij}),
    }
    CLAIM_TESTS = {
        "c1": "holds" if (best_acc, best_mcc) == (5, 5) else "partly" if 5 in (best_acc, best_mcc) else "fails",
        "c2": both(all(first(k, jk["PSSM-DT"], [jk["PSSM-DDT"], jk["PSSM-SDT"]]) for k in M3),
                   all(first(k, u90, list(h90.values())) for k in M3)),
        "c3": both(all(first(k, jk["PSSM-DT"], [jk[e] for e in four]) for k in M3),
                   all(first(k, u90, list(e90.values())) for k in M3)),
        "c4": both(all(first(k, jk["PSSM-DT"], rebuilt) for k in M3),
                   all(first(k, u90, [e90["AvePscore-20"], e90["AvePscore-400"], ij]) for k in M3)),
        "c5": "holds" if all(p186[k] > r[k] for r in others_c5.values() for k in M3 if r.get(k) is not None) else "fails",
        "c6": "holds" if in_top4 == 4 else "partly" if in_top4 else "fails",
        "c7": "holds" if akh["outside_binding_region"] == 0 and akh["in_binding_region"] == len(occ) else
              "partly" if all(o["inside_contact_span"] for o in occ) else "fails",
    }

    items = []
    for it in notes["items"]:
        it = json.loads(json.dumps(it))
        iid = it["id"]
        if it.get("method") == "values":
            exp = {f["name"]: f for f in it["values"]["fields"]}
            got = {f["name"]: f for f in obs[iid]}
            missing = set(exp) - set(got)
            assert not missing, (iid, missing)
            for f in it["values"]["fields"]:
                f["observed"] = got[f["name"]]["observed"]
                if "noise" in got[f["name"]]:
                    f["noise"] = got[f["name"]]["noise"]
        elif it.get("method") == "pixels":
            fig, curve = it["pixels_from"]
            s = scores[fig][curve]
            it["pixels"] = {"tolerance_px": s["tolerance_px"],
                            "published_near_ours": s["published_near_ours"],
                            "ours_near_published": s["ours_near_published"],
                            "threshold": s["threshold"], "controls": s["controls"]}
            del it["pixels_from"]
            if pixel_reading(s) == "inconclusive":  # a near miss scores higher: compare in data units
                it["method"] = "values"
                it["values"] = {"tolerance": {"abs": TPR_TOLERANCE},
                                "fields": [{"name": f"TPR (%) at {g['fpr']}% false positives",
                                            "expected": g["published_tpr"], "observed": g["our_tpr"]}
                                           for g in s["tpr_gap"]]}
                it.setdefault("assumptions", []).append(READING)
        if it.get("kind") == "figure" and it.get("method") != "none" and it.get("outputs"):
            fig = Path(it["outputs"][0]).name.split("_")[0]
            it["layout"] = {"drawn_on_published": bool(scores["layout"][fig]["drawn_on_published"])}
        if iid == "code.definition":
            it["check"] = {"passed": bool(defn["passed"]),
                           "detail": f"pssmdt.pssm_dt equals the transliterated BioSeq-Analysis2.0 loops on {defn['pssms']} PSSMs "
                                     f"(largest relative difference {defn['max_relative_difference']:.1e})"}
        elif iid == "package":
            it["check"] = {"passed": bool(pkg.get("passed")), "detail": pkg.get("detail", "")}
        items.append(it)

    # text.arithmetic is checked against the finished items, so it comes last
    ar = j(run / "arithmetic.json")
    ok, problems, checked = arithmetic_record(ar, items)
    slips = sum(not c["comes_back"] for c in ar["claims"])
    for it in items:
        if it["id"] == "text.arithmetic":
            it["check"] = {"passed": ok,
                           "detail": f"{ar['came_back']} of {ar['total']} statements recomputed from the paper's own tables come back "
                                     f"(run/arithmetic.json). The check is on our record, not on the paper: each of the other {slips} "
                                     f"must be recorded on the item it belongs to ({checked} records), "
                                     + ("and is" if ok else "and these are not: " + "; ".join(problems))}
    claims = json.loads(json.dumps(notes.get("claims", [])))
    for c in claims:
        c["result"] = CLAIM_TESTS[c["id"]]
        if c["id"] in CLAIM_DETAIL:
            c["detail"] = CLAIM_DETAIL[c["id"]]
    res = {"schema": "paper2repro/results/v1", "paper": notes["paper"], "run": notes["run"],
           "skill": notes["skill"], "session": {"ledger": "session/ledger.json"}, "items": items,
           "claims": claims}
    Path(out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    r = subprocess.run([sys.executable, str(HERE / "check_results.py"), out, "--write", "--skip-files"],
                       capture_output=True, text=True)
    print(r.stdout + r.stderr)
    sys.exit(r.returncode)


if __name__ == "__main__":
    main(*sys.argv[1:8])
