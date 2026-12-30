"""Figs 1 and 6 redrawn on the published pixels and scored (added after review on #61).

Fig. 1: the shifting and scaling examples. The paper prints no values; we read the 30 marker values off
the figure (axes from the frame: x 0 to 6, y 0 to 65 and 0 to 90), redraw both panels and score them
with wrong-input and near-miss controls. G1's fifth shifting value is under the legend; we take 49
(G2 + 30, the shift of the other four points), and the legend is left out of the score.

Fig. 6: the profile plots of panels (a) GDS825, (b) Yeast KY, (c) Yeast cell cycle, (d) Sporulation and
(e) Thaliana. The paper does not name the modules. For each dataset we run GeCON on the standardised genes
over tau 15, 20, 25 and theta 0.6, 0.7, 0.8. The module we draw is chosen by a rule that does not use the
pixel score: the setting is tau 20 and theta 0.8, the setting of Tables 4 and 5, and the module is the one
holding the most legible gene labels of the network panel (b, d, e; ties: the larger module), or the largest
where no label is in our data (a, c). The module chosen the same way at each of the other eight settings is
a near-miss control (left out when it is the same gene set as ours), random gene sets of the same size are
wrong-input controls. Lines are drawn with their own values and cut
at the axes box; the points outside the published y limits are counted, not clipped. Beside the pixel
score each panel gets its envelope (lowest and highest line at each condition, in data units) against the
published ink. The network drawings have no axes; their legible labels are compared with our module. The
heat maps are not compared: their row order and colour scale are not stated.

Usage: fig1_fig6.py DOWNLOADS PUBLISHED_DIR OUTDIR
"""
import gzip, json, os, sys
import numpy as np
from PIL import Image
from scipy.stats import hypergeom

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figscore as fs
import gecon

FIG1 = {  # read off the figure; see the docstring
    "shifting": {"frame": (79.0, 555.0, 44.0, 485.5), "ylim": (0, 65), "legend": (400, 556, 40, 170), "markers": ["*", "*", "o"],
                 "series": {"G1": [40, 45, 60, 35, 49], "G2": [10, 15, 30, 5, 19], "G3": [5, 10, 25, 1, 9]}},
    "scaling": {"frame": (705.0, 1181.0, 43.0, 485.5), "ylim": (0, 90), "legend": (1025, 1182, 40, 170), "markers": ["*", "*", "s"],
                "series": {"G1": [28, 35, 85, 18, 50], "G2": [10, 15, 20, 5, 11], "G3": [3, 5, 7, 1, 6]}},
}
FIG6 = {  # frames of the profile panels (x0, x1, y0, y1), found from the frame lines; axis limits from the labels
    "a": {"frame": (569.5, 800.0, 213.5, 390.5), "xlim": (1, 4), "ylim": (-5, 5), "dataset": "GDS825"},
    "b": {"frame": (575.5, 792.5, 623.5, 790.5), "xlim": (1, 17), "ylim": (3, 10), "dataset": "Yeast KY"},
    "c": {"frame": (585.5, 794.0, 1024.0, 1193.5), "xlim": (1, 17), "ylim": (0, 4000), "dataset": "Yeast cell cycle"},
    "d": {"frame": (576.5, 797.5, 1421.0, 1592.5), "xlim": (1, 7), "ylim": (-2, 2), "dataset": "Sporulation"},
    "e": {"frame": (581.5, 813.5, 1837.0, 2003.5), "xlim": (1, 8), "ylim": (-1, 2), "dataset": "Thaliana"},
}
LEGIBLE = {  # gene labels legible in the network panels (read at 2.5x to 3x)
    "a": "FGL2 CPA1 ARSE APBB1IP HLA-DQB1 NKIRAS2 STMN1 MARCO ATP13A3 ARSB ABCB1 UCP3 ADH1B TOPBP1 CAMK1D DMPK CD53 FAM149B1".split(),
    "b": "YKR057W YPL081W YJL190C YJL177W YLR448W YML026C YJL189W YLR325C YKR094C YJL136C YLR167W YIR029W YOL127W YPR102C YOR312C YLR029C YLR333C YMR194W YLR406C YKL006W".split(),
    "d": "YGL170C YOR255W YJL037W YLR227C YLR213C YDR042C YDR523C YDR522C YOL015W YGR059W YDL114W YOR214C YJL038C".split(),
    "e": "PAL TCH4 TCH1 ACT UBIQ MBP SAM GST1 AWI31 HPL TSA EREC PGK PLC1 LECRK HIN1 MYB68 THI2.1 F5H ARAB1 REM3 ACC2 TUFA SOD DHS1 RNS2 CYP83A1 FED1 NR GS XERO2 TCH3 MEKK1 APX1 ER5 NDK MPK3 ROF1 GF14 PR2 LOX2 AOS GST5 FAD7 HSC70".split(),
}
TAUS, THETAS = (15.0, 20.0, 25.0), (0.6, 0.7, 0.8)
RULE_TAU, RULE_THETA = 20.0, 0.8  # the setting of Tables 4 and 5 (enrichment.py)
SPO_RMS = 1.6  # sporulation gene filter: root mean square of the seven log2 ratios above 1.6


def lines_mask(shape, frame, xlim, ylim, rows, width=1, markers=None, msize=16):
    x0, x1, y0, y1 = frame
    c = None
    for k, row in enumerate(rows):
        xs = x0 + (np.arange(1, len(row) + 1) - xlim[0]) / (xlim[1] - xlim[0]) * (x1 - x0)
        ys = y1 - (np.asarray(row, float) - ylim[0]) / (ylim[1] - ylim[0]) * (y1 - y0)  # not clipped: the region mask cuts the drawing at the axes box
        c = fs.draw_series(shape, list(zip(xs, ys)), width=width, canvas=c, marker=markers[k] if markers else None, msize=msize)
    return np.asarray(c) < 128


def region(shape, frame, inset=3, legend=None):
    x0, x1, y0, y1 = frame
    m = np.zeros(shape[:2], bool)
    m[int(y0) + inset:int(y1) - inset + 1, int(x0) + inset:int(x1) - inset + 1] = True
    if legend:
        lx0, lx1, ly0, ly1 = legend
        m[ly0:ly1, lx0:lx1] = False
    return m


def fig1(pubdir, outdir):
    img = fs.load_rgb(os.path.join(pubdir, "fig1.jpg"))
    g = img.mean(2)
    res, pub_all, our_all, ours_col = {}, np.zeros(img.shape[:2], bool), np.zeros(img.shape[:2], bool), []
    colours = {"shifting": {"G1": (220, 30, 30), "G2": (0, 0, 0), "G3": (30, 30, 220)},
               "scaling": {"G1": (30, 30, 220), "G2": (0, 0, 0), "G3": (220, 30, 30)}}
    for name, p in FIG1.items():
        reg = region(img.shape, p["frame"], inset=12, legend=p["legend"])  # 12 px: the tick marks
        pub = (g < 200) & reg & ~((img.max(2) - img.min(2) < 40) & (g > 120))  # ink: dark or coloured
        pub_all |= pub

        def draw(series):
            return lines_mask(img.shape, p["frame"], (0, 6), p["ylim"], list(series.values()), width=1, markers=p["markers"], msize=12) & reg

        ours = draw(p["series"])
        our_all |= ours
        for j, (k, v) in enumerate(p["series"].items()):
            ours_col.append((lines_mask(img.shape, p["frame"], (0, 6), p["ylim"], [v], width=1, markers=[p["markers"][j]], msize=12) & reg, colours[name][k]))
        sc = fs.score(pub, ours)
        other = FIG1["scaling" if name == "shifting" else "shifting"]["series"]
        controls = [{"name": f"the {'scaling' if name == 'shifting' else 'shifting'} panel's values", "kind": "wrong_input", "score": fs.score(pub, draw(other))["score"]},
                    {"name": "conditions in reverse order", "kind": "wrong_input", "score": fs.score(pub, draw({k: v[::-1] for k, v in p["series"].items()}))["score"]}]
        yr = p["ylim"][1] - p["ylim"][0]
        for nm, f in (("amplitude x1.05", lambda v: list(np.mean(v) + 1.05 * (np.array(v) - np.mean(v)))),
                      ("amplitude x0.95", lambda v: list(np.mean(v) + 0.95 * (np.array(v) - np.mean(v)))),
                      ("shifted +2% of the y range", lambda v: [x + 0.02 * yr for x in v]),
                      ("each value +1 unit", lambda v: [x + 1 for x in v])):
            controls.append({"name": nm, "kind": "near_miss", "score": fs.score(pub, draw({k: f(v) for k, v in p["series"].items()}))["score"]})
        # GeCON on the example: the three genes of each panel should be positively connected
        X = np.array(list(p["series"].values()), float)
        s = gecon.supports(X)
        ptest = {}
        names3 = list(p["series"])
        for tau in TAUS:
            st = gecon.supports(X, tau=tau)
            conn = lambda sx: bool(all(gecon.network(sx)[i, j] == 1 for i in range(3) for j in range(3) if i != j))
            moved = 0
            for i in range(3):
                for k in range(5):
                    for dv in (-1, 1):
                        Y = X.copy()
                        Y[i, k] += dv
                        moved += conn(gecon.supports(Y, tau=tau))
            ptest[f"{tau:g}"] = {"all_pairs_positive": conn(st),
                                 "all_pairs_positive_at_theta_0.4": bool(all(gecon.network(st, 0.4)[i, j] == 1 for i in range(3) for j in range(3) if i != j)),
                                 "total_support": {f"{names3[i]}-{names3[j]}": round(float(st.total[i, j]), 4) for i in range(3) for j in range(i + 1, 3)},
                                 "connected_with_one_value_moved_by_one_unit": f"{moved} of 30"}
        res[name] = {**sc, "controls": controls, "values": p["series"], "pattern_test_by_tau": ptest,
                     "supports_pos": [[round(float(s.pos[i, j]), 4) for j in range(3)] for i in range(3)],
                     "supports_neg": [[round(float(s.neg[i, j]), 4) for j in range(3)] for i in range(3)],
                     "all_pairs_positive": bool(all(gecon.network(s)[i, j] == 1 for i in range(3) for j in range(3) if i != j))}
    res["combined"] = fs.score(pub_all, our_all)
    fs.save_ours(img, pub_all, ours_col, os.path.join(outdir, "figures", "fig1_ours.png"))
    fs.save_overlay(img, pub_all, our_all, os.path.join(outdir, "figures", "fig1_overlay.png"))
    return res


def kayee(path):
    rows = [l.rstrip("\n").split("\t") for l in open(path)]
    body = [r for r in rows[1:] if len(r) > 18]
    return [r[0].upper() for r in body], [int(r[1]) for r in body], np.array([[float(v) for v in r[2:19]] for r in body])


def gds825(path):
    sym, vals, inside = [], [], False
    with gzip.open(path, "rt", encoding="latin-1") as f:
        for line in f:
            if line.startswith("!dataset_table_begin"):
                inside = True
                next(f)
                continue
            if line.startswith("!dataset_table_end"):
                break
            if inside:
                p = line.rstrip("\n").split("\t")
                try:
                    v = [float(x) for x in p[2:]]
                except ValueError:
                    continue
                sym.append(p[1].upper())
                vals.append(v)
    return sym, np.array(vals)


def sporulation(path, rms=SPO_RMS):
    """Chu et al. 1998, spospread.txt: the seven sporulation time points as log2 of the red/green ratio
    (the file prints green/red), genes kept when the root mean square of the seven values exceeds rms."""
    rows = [l.rstrip("\n").split("\t") for l in open(path, encoding="latin-1")]
    head = rows[0]
    cols = [head.index(f"t{t} g/r ratio") for t in ("0", "0.5", "2", "5", "7", "9", "11.5")]
    orf, vals = [], []
    for r in rows[1:]:
        try:
            v = [float(r[c]) for c in cols]
        except (ValueError, IndexError):
            continue
        if min(v) > 0:
            orf.append(r[0].upper())
            vals.append(v)
    L = -np.log2(np.array(vals))
    keep = np.sqrt((L ** 2).mean(1)) > rms
    return [o for o, k in zip(orf, keep) if k], L[keep], len(orf)


def thaliana(path):
    """The example file of the page Table 3 cites for Thaliana: accession, gene name, eight values."""
    rows = [l.rstrip("\n").split("\t") for l in open(path, encoding="latin-1") if l.strip() and not l.startswith("#")]
    rows = [r for r in rows if len(r) >= 10]
    return [r[1].strip().upper() for r in rows], np.array([[float(v) for v in r[2:10]] for r in rows])


def zscore(X):
    sd = X.std(1, keepdims=True)
    return (X - X.mean(1, keepdims=True)) / np.where(sd == 0, 1, sd)


def envelope(mask, frame, xlim, ylim, n):
    """Lowest and highest inked data value at each of the n conditions (the pixel column of the condition,
    one pixel either side), or None where the column has no ink."""
    x0, x1, y0, y1 = frame
    lo, hi = [], []
    for k in range(1, n + 1):
        c = int(round(x0 + (k - xlim[0]) / (xlim[1] - xlim[0]) * (x1 - x0)))
        c = min(max(c, int(x0) + 4), int(x1) - 4)  # the first and last condition sit on the frame line
        ys = np.where(mask[:, c - 1:c + 2].any(1))[0]
        if not len(ys):
            lo.append(None)
            hi.append(None)
            continue
        val = lambda y: ylim[0] + (y1 - y) / (y1 - y0) * (ylim[1] - ylim[0])
        lo.append(round(float(val(ys.max())), 4))
        hi.append(round(float(val(ys.min())), 4))
    return lo, hi


def envelope_gap(pub, ours, frame, xlim, ylim, n):
    """Mean absolute difference between the published and our envelope, as a share of the y range."""
    (pl, ph), (ol, oh) = envelope(pub, frame, xlim, ylim, n), envelope(ours, frame, xlim, ylim, n)
    span = ylim[1] - ylim[0]
    d = lambda a, b: [abs(x - y) / span for x, y in zip(a, b) if x is not None and y is not None]
    lo, hi = d(pl, ol), d(ph, oh)
    return {"lower": round(float(np.mean(lo)), 4) if lo else None, "upper": round(float(np.mean(hi)), 4) if hi else None}


def fig6(downloads, pubdir, outdir):
    img = fs.load_rgb(os.path.join(pubdir, "fig6.jpg"))
    g = img.mean(2)
    rng = np.random.default_rng(6)
    data = {}  # panel -> (gene names, values drawn, values GeCON runs on before standardising)
    gk, ck, K = kayee(os.path.join(downloads, "logcho_237_4class.txt"))
    _, _, KN = kayee(os.path.join(downloads, "normcho_237_4class.txt"))
    data["b"] = (gk, K, KN)
    gc, cc, C = kayee(os.path.join(downloads, "raw_cellcycle_384_17.txt"))
    data["c"] = (gc, C, C)
    sym, G = gds825(os.path.join(downloads, "GDS825.soft.gz"))
    sd = G.std(1)
    keep = np.argsort(-sd, kind="mergesort")[:277]  # the paper's 277 genes: the most variable, our filter
    data["a"] = ([sym[i] for i in keep], G[keep], G[keep])
    so, S, spo_all = sporulation(os.path.join(downloads, "spospread.txt"))
    data["d"] = (so, zscore(S), S)  # the panel's axis runs -2 to 2: standardised values
    tg, T = thaliana(os.path.join(downloads, "ClusterData.txt"))
    data["e"] = (tg, T, T)
    leg_idx = [i for i, s_ in enumerate(sym) if s_ in set(LEGIBLE["a"])]
    res, pub_all, our_all = {}, np.zeros(img.shape[:2], bool), np.zeros(img.shape[:2], bool)
    for key, p in FIG6.items():
        genes, raw, base = data[key]
        n = raw.shape[1]
        reg = region(img.shape, p["frame"], inset=3)
        pub = (g < 170) & reg
        draw = lambda rows: lines_mask(img.shape, p["frame"], p["xlim"], p["ylim"], rows) & reg
        Z = zscore(base)
        legible = [x for x in LEGIBLE.get(key, []) if x in set(genes)]
        by_labels = len(legible) > 0
        grid = []
        for tau in TAUS:
            s = gecon.supports(Z, tau=tau)
            for th in THETAS:
                mods = gecon.modules(gecon.network(s, th), 5)
                row = {"tau": tau, "theta": th, "modules": len(mods), "genes": 0, "score": 0.0, "labels": 0}
                if mods:
                    hits = [len({genes[i] for i in m} & set(legible)) for m in mods]
                    k = max(range(len(mods)), key=lambda j: (hits[j], len(mods[j]), -j))  # most labels, then the largest
                    m = mods[k]
                    row.update(genes=len(m), members=m, module_rank=k + 1, labels=hits[k],
                               score=fs.score(pub, draw(raw[m]))["score"],
                               envelope_gap=envelope_gap(pub, draw(raw[m]), p["frame"], p["xlim"], p["ylim"], n))
                grid.append(row)
        best = next(r for r in grid if r["tau"] == RULE_TAU and r["theta"] == RULE_THETA)
        rule = ("at tau 20 and theta 0.8, the setting of Tables 4 and 5, " +
                ("the module holding the most legible network labels" if by_labels else "the largest module"))
        if not best["genes"]:
            raise SystemExit(f"fig6 {key}: no module of 5 genes or more at the rule's setting")
        m = best["members"]
        ours = draw(raw[m])
        sc = fs.score(pub, ours)
        controls = []
        for k in range(3):
            pick = rng.choice(len(raw), len(m), replace=False)
            cm = draw(raw[pick])
            controls.append({"name": f"{len(m)} random genes of the dataset (draw {k + 1})", "kind": "wrong_input",
                             "score": fs.score(pub, cm)["score"],
                             "envelope_gap": envelope_gap(pub, cm, p["frame"], p["xlim"], p["ylim"], n)})
        for r in grid:
            if r is best or r["genes"] == 0:
                continue
            if r["members"] == m:
                r["same_module_as_ours"] = True  # the same gene set: not a different variant, so not a control
                continue
            controls.append({"name": f"the module at tau {r['tau']:g}, theta {r['theta']:g} ({r['genes']} genes)", "kind": "near_miss",
                             "score": r["score"], "envelope_gap": r["envelope_gap"]})
        member_names = {genes[i] for i in m}
        vals = raw[m]
        outside = int(((vals < p["ylim"][0]) | (vals > p["ylim"][1])).sum())
        pl, ph = envelope(pub, p["frame"], p["xlim"], p["ylim"], n)
        ol, oh = envelope(ours, p["frame"], p["xlim"], p["ylim"], n)
        N, K_, k_ = len(genes), len(legible), len(m)
        res[key] = {**sc, "dataset": p["dataset"], "rule": rule, "setting": {"tau": best["tau"], "theta": best["theta"]},
                    "module_rank": best["module_rank"], "genes": len(m), "genes_in_dataset": N, "conditions": n,
                    "points_outside_published_limits": outside, "points": int(vals.size),
                    "y_range_of_ours": [round(float(vals.min()), 3), round(float(vals.max()), 3)],
                    "envelope": {"published_lower": pl, "published_upper": ph, "ours_lower": ol, "ours_upper": oh,
                                 "gap": envelope_gap(pub, ours, p["frame"], p["xlim"], p["ylim"], n)},
                    "grid": [{k: v for k, v in r.items() if k != "members"} for r in grid], "controls": controls,
                    "legible_labels": LEGIBLE.get(key),
                    "legible_in_module": sorted(x for x in legible if x in member_names),
                    "legible_in_data": sorted(legible),
                    "labels_expected_by_chance": round(K_ * k_ / N, 2) if K_ else None,
                    "labels_p_hypergeometric": float(f"{hypergeom.sf(len([x for x in legible if x in member_names]) - 1, N, K_, k_):.3g}") if K_ else None,
                    "sign_counts": None}
        A = gecon.network(gecon.supports(Z, tau=best["tau"]), best["theta"])
        sub = A[np.ix_(m, m)]
        res[key]["sign_counts"] = {"positive_edges": int((np.triu(sub, 1) == 1).sum()), "negative_edges": int((np.triu(sub, 1) == -1).sum())}
        if key == "a":  # the legible network genes, all their probes, from the whole data set
            lg = G[leg_idx]
            res[key]["legible_probes"] = {
                "genes": sorted({sym[i] for i in leg_idx}), "probes": len(leg_idx),
                "range": [round(float(lg.min()), 3), round(float(lg.max()), 3)],
                "score": fs.score(pub, draw(lg))["score"],
                "random_probe_sets": [fs.score(pub, draw(G[rng.choice(len(G), len(leg_idx), replace=False)]))["score"] for _ in range(3)]}
            res[key]["legible_in_whole_dataset"] = res[key]["legible_probes"]["genes"]
        if key == "d":  # hypotheses for the sporulation panel, each drawn and scored the same way
            lab = [genes.index(x) for x in legible]
            s9 = gecon.modules(gecon.network(gecon.supports(Z, tau=RULE_TAU), 0.9), 5)
            m9 = max(s9, key=lambda mm: (len({genes[i] for i in mm} & set(legible)), len(mm))) if s9 else []
            res[key]["variants"] = {
                "the legible label genes alone": {"genes": len(lab), "score": fs.score(pub, draw(raw[lab]))["score"],
                                                  "mean_profile": [round(float(v), 3) for v in raw[lab].mean(0)]},
                "green/red instead of red/green (profiles inverted)": {"genes": len(m), "score": fs.score(pub, draw(-raw[m]))["score"]},
                "theta 0.9 (all six edges must match)": {"genes": len(m9), "score": fs.score(pub, draw(raw[m9]))["score"] if m9 else 0.0},
                "log2 ratios, not standardised": {"genes": len(m), "score": fs.score(pub, draw(base[m]))["score"]}}
            # The network's labels and the profile panel may be two modules: every module at theta 0.9 scored, and
            # the best kept. It is chosen by its score, so it is a search, recorded as a hypothesis, never drawn as ours.
            scored = sorted(((fs.score(pub, draw(raw[mm]))["score"], mm) for mm in s9), key=lambda t: -t[0])
            if scored:
                bs, bm = scored[0]
                res[key]["variants"]["another module (the best-scoring of the modules at tau 20, theta 0.9; chosen by its score)"] = {
                    "genes": len(bm), "score": bs, "labels": len({genes[i] for i in bm} & set(legible)),
                    "mean_profile": [round(float(v), 2) for v in raw[bm].mean(0)],
                    "random_sets_of_that_size": [fs.score(pub, draw(raw[rng.choice(len(raw), len(bm), replace=False)]))["score"] for _ in range(3)],
                    "other_modules_at_that_setting": [{"genes": len(mm), "score": sc_} for sc_, mm in scored[1:]]}
            res[key]["filter"] = {"rule": f"root mean square of the seven log2 ratios above {SPO_RMS}", "genes_with_seven_ratios": spo_all,
                                  "kept": len(genes), "kept_at": {f"{t:g}": int(len(sporulation(os.path.join(downloads, "spospread.txt"), t)[0])) for t in (1.5, 1.6, 1.61, 1.62, 1.7)}}
        pub_all |= pub
        our_all |= ours
    out = img.copy()
    out[pub_all] = 255
    out[our_all] = 0
    Image.fromarray(out.astype(np.uint8)).save(os.path.join(outdir, "figures", "fig6_ours.png"))
    fs.save_overlay(img, pub_all, our_all, os.path.join(outdir, "figures", "fig6_overlay.png"))
    return res


def main():
    downloads, pubdir, outdir = sys.argv[1:4]
    os.makedirs(os.path.join(outdir, "figures"), exist_ok=True)
    out = {"fig1": fig1(pubdir, outdir), "fig6": fig6(downloads, pubdir, outdir)}
    json.dump(out, open(os.path.join(outdir, "fig1_fig6.json"), "w"), indent=1)
    for k in ("shifting", "scaling"):
        r = out["fig1"][k]
        print("fig1", k, r["score"], "best control", max(c["score"] for c in r["controls"]), "positive", r["all_pairs_positive"])
    for k, r in out["fig6"].items():
        print("fig6", k, r["genes"], r["setting"], r["score"], "controls", sorted(c["score"] for c in r["controls"])[-3:],
              "legible", len(r["legible_in_module"]), "of", len(r["legible_in_data"]), "outside", r["points_outside_published_limits"],
              "envelope gap", r["envelope"]["gap"], "grid", [(x["tau"], x["theta"], x["genes"], x["labels"], x["score"]) for x in r["grid"]])


if __name__ == "__main__":
    main()
