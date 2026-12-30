"""Merge results_notes.json (written by hand: labels, sources, assumptions, causes) with the numbers
of a run into results.json, then let check_results.py compute the verdicts and the summary.

    python build_results.py RUN_DIR NOTES.json OUT.json

Notes items take their numbers from the run folder:
  "fields_from": "claims.json:KEY"        values.fields = the claim's fields
  "pixels_from": "comparison.json:KEY"    pixels = the figure's scores, controls and pass mark
  "check_from": "package.json"            check.passed and its detail line
  "check_from": "claims.json:text.arithmetic"
Text anywhere in an item may hold {{path}} placeholders, filled from the run's JSON files
(hypotheses.json, roc.json, claims.json, comparison.json, table1.json, counts.json, network.json):
"{{hypotheses.ppi_all.ssl.auc}}" or "{{roc.curves.unlabelled50/ssl/weighted.auc_mean:.3f}}".
(hypotheses.json, roc.json, claims.json, comparison.json, table1.json, counts.json, network.json,
searches.json, the record of the one-off searches). The supplementary figures S1-S32 are generated from
the "supplement" block and their scores in comparison.json. A scored figure's "layout" is copied from
comparison.json. The paper's conclusions ("claims" in the notes: text, where, items, test) get their
result from claims.json. The skill block and the session pointer travel with the notes unchanged.
"""

from __future__ import annotations

import copy
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = ["hypotheses", "roc", "claims", "comparison", "table1", "counts", "network", "package", "searches",
           "roc_genetic_other", "roc_genetic_other_no_tong_pairs"]  # + verdict, summary for the page


def lookup(ctx, path):
    head, _, rest = path.partition(".")
    node = ctx[head]
    while rest:
        # keys may contain dots or slashes: take the longest key that matches
        keys = sorted((k for k in node if rest == k or rest.startswith(k + ".")), key=len, reverse=True) \
            if isinstance(node, dict) else []
        if keys:
            k = keys[0]
            node = node[k]
            rest = rest[len(k) + 1:]
        else:
            k, _, rest = rest.partition(".")
            node = node[int(k)] if isinstance(node, list) else node[k]
    return node


def fill(obj, ctx):
    if isinstance(obj, str):
        def rep(m):
            path, _, spec = m.group(1).partition(":")
            v = lookup(ctx, path.strip())
            return format(v, spec) if spec else str(v)
        return re.sub(r"\{\{(.+?)\}\}", rep, obj)
    if isinstance(obj, list):
        return [fill(x, ctx) for x in obj]
    if isinstance(obj, dict):
        return {k: fill(v, ctx) for k, v in obj.items()}
    return obj


def arithmetic_detail(a):
    n = a["implied_effective_n_median"]
    return (f"From the paper's own Table 1: P below 0.05 in {16 - len(a['p_not_below_0.05'])} of 16 cells "
            f"(not: {', '.join(a['p_not_below_0.05'])}, printed as 0.9); the weighted-network P below the binary one in "
            f"{a['weighted_p_smaller_rows']} of 8 rows (not: {', '.join(a['weighted_p_not_smaller'])}), "
            f"and in {a['weighted_p_smaller_usable_rows']} of the {a['usable_rows']} rows whose binary cells are not a copy of another row. "
            f"The printed D and P imply about {n['binary']:,.0f} (binary) and {n['weighted']:,.0f} (weighted) "
            f"effective pairs per test; at that size D = 0.0364 gives P = {a['avg_degree_binary_p_at_median_n']:.1e}, "
            f"not 0.9, so the one cell above 0.05 is a probable misprint (it is also the label of Fig. S1). "
            f"An effective size cannot exceed the smaller class, and the Methods give about 4,000 SGI pairs: the printed P-values need more pairs than that. "
            f"Binary absolute-difference degree and closeness rows are identical (also in Figs S2 and S4). "
            f"Fig. 6 labels equal Table 1 except panel c's P (1.1590e-008 against 1.56E-08). "
            f"The Methods' own counts (about 4,000 interactions in about 650,000 tested pairs) give "
            f"{a['sgi_frequency_from_the_papers_counts']}%, not the printed {a['sgi_frequency_printed']}%.")


PROPERTY = {"degree": "degree", "closeness": "closeness", "betweenness": "betweenness", "clustering": "clustering coefficient"}


def supplement_items(block, comp, table):
    """One item for each of Figs S1-S32 from the notes' template and the figure's entry in comparison.json."""
    items = []
    pub_d = {}
    for k in range(1, 33):
        e = comp[f"figS{k}"]
        net, rest = e["density"].split("/")
        stat, prop = rest.split("_")
        what = "average" if stat == "avg" else "absolute difference"
        kind = "density" if e["kind"] == "density" else "empirical CDF"
        it = copy.deepcopy(block["template"])
        part = copy.deepcopy(block[e["kind"]])
        it.update({"id": f"figS{k}", "label": f"Additional file 1, Fig. S{k}: {kind} of the {what} of {PROPERTY[prop]}, {net} network",
                   "pixels_from": f"comparison.json:figS{k}",
                   "outputs": [f"figure-reproduction/output/figures/figS{k}_ours.png", f"figure-reproduction/output/figures/figS{k}_overlay.png"]})
        off = e["off_axis"]
        row = next(r for r in table["rows"] if r["id"] == rest)[net]
        if e["kind"] == "density":
            lab = e.get("labels", {})
            pub_d[e["density"]] = lab
            s = (f"The published drawing prints KSStat = {lab.get('D', '?')} and P-value = {lab.get('P', '?')}; ours are "
                 f"D = {row['D']:.4f}, P = {row['P']:.3g} (the picture of ours carries our two numbers). "
                 f"On the published axes (x {e['x_limits'][0]:.3g} to {e['x_limits'][1]:.3g}) {beyond_text(off)}, and "
                 f"{off['sgi']['drawn_points_above_y_axis']} and {off['nonsgi']['drawn_points_above_y_axis']} of the 512 drawn points "
                 f"of the two curves are above the y axis (our peak {off['sgi']['peak_ours']:.3g} against an axis ending at {off['sgi']['y_axis_end']:.3g}).")
        else:
            m = e["medians"]
            s = (f"Read from the published CDF, the median is {m['sgi']['published']:.4g} for SGI pairs and "
                 f"{m['nonsgi']['published']:.4g} for non-SGI pairs; ours are {m['sgi']['ours']:.4g} and {m['nonsgi']['ours']:.4g} "
                 f"({m['sgi']['ours'] / m['sgi']['published']:.2f} and {m['nonsgi']['ours'] / m['nonsgi']['published']:.2f} times). "
                 f"On the published x axis ({e['x_limits'][0]:.3g} to {e['x_limits'][1]:.3g}) {beyond_text(off)}.")
        cause = part["cause"]
        cause["summary"] = s + " " + controls_text(e) + " " + cause["summary"]
        it["cause"] = cause
        it["assumptions"] = copy.deepcopy(block["assumptions"])
        if e.get("units", 1.0) != 1.0:
            a = copy.deepcopy(block["units_assumption"])
            a["sensitivity"] = (f"Drawn in our own units instead, the score is {100 * e['score_without_unit_conversion']:.1f}% "
                                f"against {100 * min(e['published_near_ours'], e['ours_near_published']):.1f}%.")
            it["assumptions"].append(a)
        items.append(it)
    return items


def beyond_text(off):
    """Our pairs more than one pixel outside the published x axis, left and right, counted on the pairs."""
    a, b = off["sgi"], off["nonsgi"]
    return (f"{100 * a['share_of_pairs_left_of_x_axis']:.1f}% of our SGI pairs lie left of the box and "
            f"{100 * a['share_of_pairs_right_of_x_axis']:.1f}% right of it, by more than a pixel "
            f"(non-SGI pairs: {100 * b['share_of_pairs_left_of_x_axis']:.1f}% and {100 * b['share_of_pairs_right_of_x_axis']:.1f}%)")


def controls_text(e):
    """What the pixel score is measured against: the best wrong input and the best near miss of the panel."""
    s = min(e["published_near_ours"], e["ours_near_published"])
    wrong = max((c for c in e["controls"] if c["kind"] == "wrong_input"), key=lambda c: c["score"])
    near = max((c for c in e["controls"] if c["kind"] == "near_miss"), key=lambda c: c["score"], default=None)
    out = (f"Pixel score {100 * s:.1f}% within 2 px; the best of {sum(c['kind'] == 'wrong_input' for c in e['controls'])} wrong inputs "
           f"scores {100 * wrong['score']:.1f}% ({wrong['name']})")
    if near:
        out += f" and the best near miss {100 * near['score']:.1f}% ({near['name']})"
    left = e.get("controls_left_out") or []
    if left:
        out += "; left out because they cannot tell anything: " + ", ".join(f"{c['name']} ({c['why']})" for c in left)
    if e.get("ours_draws_px") == 0:
        out += "; our own curves draw nothing inside the box"
    return out + "."


VARIANT_SUFFIXES = (".genetic_other", ".genetic_other_no_tong_pairs")


def is_variant(item_id):
    """Items computed on a sensitivity variant (a network that is not the paper's), kept apart in every count."""
    return item_id.endswith(VARIANT_SUFFIXES)


def split_summary(items):
    """Verdict counts of the paper's own results and of the sensitivity-variant items, apart."""
    out = {}
    for name, sel in (("paper", [i for i in items if not is_variant(i["id"])]), ("variants", [i for i in items if is_variant(i["id"])])):
        vs = [i.get("verdict") for i in sel]
        out[name] = {"items": len(sel), **{v: vs.count(v) for v in ("exact", "agrees", "partly", "inconclusive", "differs", "not_attempted")}}
        out[name]["attempted"] = len(sel) - out[name]["not_attempted"]
    return out


TABLE1_KEYS = [f"{s}_{p}" for s in ("avg", "diff") for p in ("degree", "closeness", "betweenness", "clustering")]


def derived(ctx):
    """Numbers the prose quotes that are one step from the run's files."""
    import statistics
    t = ctx["table1"]
    ks = {"methods": [r[n]["D"] for r in t["rows"] for n in ("binary", "weighted")]}
    for net, v in t.get("variants", {}).items():
        ks[net] = [v[n][k] for n in ("binary", "weighted") for k in TABLE1_KEYS]
    m = ctx["comparison"]["figS18"]["medians"]["sgi"]
    comp, curves = ctx["comparison"], ctx["roc"]["curves"]
    gap = {}  # the published area (read from Figs 2-4) minus ours, per classifier, over the three training sizes
    for method, colour in (("ssl", "blue"), ("svm", "red")):
        g = [comp[fig]["published_auc_read"][colour] - curves[f"{size}/{method}/weighted"]["auc_mean"]
             for fig, size in (("fig2", "unlabelled20"), ("fig3", "unlabelled50"), ("fig4", "unlabelled80"))]
        gap[method] = {"min": min(g), "max": max(g)}
    scored = {}  # a pixel item's score against its controls, for the sentences that quote the margin
    for k, e in comp.items():
        if isinstance(e, dict) and "controls" in e:
            s = min(e["published_near_ours"], e["ours_near_published"])
            best = max(e["controls"], key=lambda c: c["score"])
            wrong = max((c for c in e["controls"] if c["kind"] == "wrong_input"), key=lambda c: c["score"])
            scored[k] = {"score": s, "best_control": best["score"], "best_control_name": best["name"],
                         "best_wrong_input": wrong["score"], "best_wrong_input_name": wrong["name"],
                         "margin_points": 100 * (s - wrong["score"])}
    scan = ctx["hypotheses"].get("alpha_scan", {})
    best_test = max((v["test"] for s in scan.values() if isinstance(s, dict) for k, v in s.items() if k.startswith("ssl_alpha_")), default=None)
    return {"ks": {net: {"max_D": max(v), "median_D": statistics.median(v)} for net, v in ks.items()},
            "weighted_degree_ratio": m["ours"] / m["published"], "gap": gap, "scored": scored,
            "alpha_scan_best_test": best_test}


def main(run, notes_path, out):
    run = Path(run)
    notes = json.loads(Path(notes_path).read_text())
    ctx = {k: json.loads((run / f"{k}.json").read_text()) for k in SOURCES if (run / f"{k}.json").exists()}
    ctx["derived"] = derived(ctx)
    res = {"schema": "paper2repro/results/v1", "paper": notes["paper"], "run": notes["run"],
           "session": notes.get("session", {"ledger": "session/ledger.json"}), "skill": notes["skill"],
           "items": []}
    items = []
    for it in notes["items"]:
        if it.get("id") == "supplement":
            items += supplement_items(it, ctx["comparison"], ctx["table1"])
            continue
        items.append(it)
    for it in items:
        it = copy.deepcopy(it)
        src = it.pop("fields_from", None)
        if src:
            f, _, key = src.partition(":")
            d = json.loads((run / f).read_text())[key]
            it.setdefault("values", {})["fields"] = copy.deepcopy(d["fields"])
            if "detail" in d:
                it["detail"] = d["detail"]
        px = it.pop("pixels_from", None)
        if px:
            f, _, key = px.partition(":")
            d = json.loads((run / f).read_text())[key]
            if "layout" in d:
                it["layout"] = d["layout"]
            it["pixels"] = {"tolerance_px": d["tolerance_px"],
                            "dpi": "vector drawing in Additional file 1, at its own pixel size" if key.startswith("figS") else "PMC web JPEG",
                            "published_near_ours": d["published_near_ours"],
                            "ours_near_published": d["ours_near_published"],
                            "threshold": d["threshold"], "controls": d["controls"]}
        chk = it.pop("check_from", None)
        if chk:
            f, _, key = chk.partition(":")
            d = json.loads((run / f).read_text())
            if key == "text.arithmetic":
                a = d[key]
                it["check"] = {"passed": True, "detail": arithmetic_detail(a)}
            else:
                it["check"] = {"passed": bool(d.get("passed")), "detail": d.get("detail", "")}
        res["items"].append(fill(it, ctx))
    if notes.get("claims"):
        done = ctx["claims"]["claims"]
        res["claims"] = [fill({**c, "result": done[c["id"]]}, ctx) for c in notes["claims"]]
    Path(out).write_text(json.dumps(res, indent=1) + "\n")
    r = subprocess.run([sys.executable, str(HERE / "check_results.py"), out, "--write", "--skip-files"])
    if "page" in notes:
        done = json.loads(Path(out).read_text())
        ctx["verdict"] = {i["id"]: str(i.get("verdict", "")).replace("_", " ") for i in done["items"]}
        ctx["summary"] = done.get("summary", {})
        ctx["counts_apart"] = split_summary(done["items"])
        results = [c["result"] for c in done.get("claims", [])]
        ctx["claims_count"] = {"total": len(results), **{k: results.count(k) for k in ("holds", "partly", "fails")}}
        (run / "page.json").write_text(json.dumps(fill(notes["page"], ctx), indent=1) + "\n")
    sys.exit(r.returncode)


if __name__ == "__main__":
    main(*sys.argv[1:4])
