#!/usr/bin/env python3
"""Compare the run with the paper, and draw our results on the published figures.

  compare.py PAPER_VALUES.json OUT_DIR PUBLISHED_DIR

Reads the outputs of the R steps and published_values.json (extract_published.py) in OUT_DIR; writes there
comparison.json (the fields of every item of results.json, the tests of the paper's conclusions, and the numbers the
prose quotes) and, for Figs 2 to 7, figN_ours.png and figN_overlay.png.

Every picture of ours is drawn on a copy of the published picture (published/figure-N.png, the page of the PDF at
300 dpi): the inside of each panel is cleared and our values are drawn there with the panel's own axes, which are
fitted to its tick marks and printed labels. The overlay is the published picture with our values on top in green.
Drawing uses whole pixels only (no smoothing), so the pictures are the same on every machine.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

DPI = 300
BLUE, RED, BLACK, WHITE, GREEN, MAGENTA = (5, 80, 163), (240, 77, 40), (0, 0, 0), (255, 255, 255), (0, 160, 0), (220, 0, 200)
LINE3 = [(222, 20, 43), (0, 128, 54), (61, 33, 130)]                       # pairs 1, 2, 3 in Fig. 5
ROC = [(242, 240, 18), (240, 184, 3), (143, 41, 36), (168, 74, 69), (0, 0, 0)]  # levels 1 to 5 in Fig. 7

pv = json.load(open(sys.argv[1]))
out = Path(sys.argv[2])
pubdir = Path(sys.argv[3])


def load(name):
    return json.load(open(out / name))


pub = load("published_values.json")
data = {k: load(f"{k}.json") for k in ("colon", "brca1", "golub")}
pred = {k: load(f"pred_{k}.json") for k in ("colon", "brca1")}
sim, small, checks, datasets = load("sim.json"), load("sample_size.json"), load("checks.json"), load("datasets.json")
timing = {k: load(f"timing_{k}.json") for k in ("colon", "brca1", "pred_colon", "pred_brca1")}
items, claims, facts = {}, {}, {}
DS = {"colon": "Colon", "brca1": "BRCA1"}
TY = {"gap": "gap/substitution", "onoff": "on/off"}


def fld(name, expected, observed, **kw):
    f = {"name": name, "expected": expected, "observed": observed}
    f.update(kw)
    return f


def num(v):
    return None if v in (None, "NA") else float(v)


# ---------------------------------------------------------------- drawing on the published picture
class Frame:
    def __init__(self, fig):
        self.im = Image.open(pubdir / f"figure-{fig[3:]}.png").convert("RGB")
        self.clip = pub["pages"][fig]["clip_pt"]
        self.k = DPI / 72.0

    def px(self, x, y):
        return (int(round((x - self.clip[0]) * self.k)), int(round((y - self.clip[1]) * self.k)))

    def box_px(self, r):
        (a, b), (c, d) = self.px(r[0], r[1]), self.px(r[2], r[3])
        return [a, b, c, d]


def to_pt(ax, x, y):
    return (x - ax["x"]["intercept"]) / ax["x"]["slope"], (y - ax["y"]["intercept"]) / ax["y"]["slope"]


def dashed(draw, pts, fill, width, on=22, off=13):
    """A dashed polyline through whole-pixel points."""
    pos, draw_on = 0.0, True
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        t = 0.0
        while t < seg:
            left = (on if draw_on else off) - pos
            step = min(left, seg - t)
            if draw_on and seg > 0:
                a = (int(round(x0 + (x1 - x0) * t / seg)), int(round(y0 + (y1 - y0) * t / seg)))
                b = (int(round(x0 + (x1 - x0) * (t + step) / seg)), int(round(y0 + (y1 - y0) * (t + step) / seg)))
                draw.line([a, b], fill=fill, width=width)
            t += step
            pos += step
            if pos >= (on if draw_on else off) - 1e-9:
                pos, draw_on = 0.0, not draw_on


def clear(fr, draw, box, keep=()):
    """White inside a panel box (its border stays); the rectangles in keep are put back from the published picture."""
    b = fr.box_px(box)
    saved = [(fr.box_px(r), fr.im.crop(fr.box_px(r))) for r in keep if r]
    draw.rectangle([b[0] + 3, b[1] + 3, b[2] - 3, b[3] - 3], fill=WHITE)
    for r, piece in saved:
        fr.im.paste(piece, (r[0], r[1]))


def marker(draw, x, y, cls, col=None):
    if cls == 1:
        draw.polygon([(x, y - 10), (x - 9, y + 6), (x + 9, y + 6)], fill=col or BLUE)
    else:
        draw.ellipse([x - 8, y - 8, x + 8, y + 8], outline=col or RED, width=2)


def cross(draw, x, y):
    draw.line([(x - 7, y), (x + 7, y)], fill=GREEN, width=3)
    draw.line([(x, y - 7), (x, y + 7)], fill=GREEN, width=3)


def clip_line(a, b, x0, x1, y0, y1):
    """The part of the line v = a + b u inside the data rectangle, as two points, or None."""
    pts = []
    for u in (x0, x1):
        v = a + b * u
        if y0 <= v <= y1:
            pts.append((u, v))
    if b != 0:
        for v in (y0, y1):
            u = (v - a) / b
            if x0 <= u <= x1:
                pts.append((u, v))
    pts = sorted(set(pts))
    return (pts[0], pts[-1]) if len(pts) >= 2 else None


# ---------------------------------------------------------------- Tables 1 and 2
for ds in DS:
    for table, type_, keys in (("table1", "gap", ("rho", "rho0", "rho1", "S")), ("table2", "onoff", ("rho0", "rho1", "S"))):
        top = data[ds][type_]["top"]
        fields = []
        for k in range(3):
            for key in keys:
                obs = top["score"][k] if key == "S" else top[key][k]
                fields.append(fld(f"pair {k + 1}, {key}", pv[table][ds][k][key], obs))
        items[f"{table}.{ds}"] = {"method": "values", "values": {"fields": fields, "tolerance": {"printed": True}}}

# ---------------------------------------------------------------- Figs 2 and 4: scatterplots of the top pairs
outside_points = 0
swapped = []
for fig, type_ in (("fig2", "gap"), ("fig4", "onoff")):
    ours_fr, over_fr = Frame(fig), Frame(fig)
    d_ours, d_over = ImageDraw.Draw(ours_fr.im), ImageDraw.Draw(over_fr.im)
    for ds in DS:
        fields = []
        panels = [p for p in pub[fig] if p["title"].startswith(DS[ds])]
        for k, p in enumerate(panels):
            ax, box = p["axes"], p["box_pt"]
            rx = abs(ax["x"]["limits"][1] - ax["x"]["limits"][0]); ry = abs(ax["y"]["limits"][1] - ax["y"]["limits"][0])

            def match(tv):
                """One of our samples for each published one: same class, nearest, within 0.5% of each axis range."""
                mine = list(zip(tv["x"], tv["y"], tv["class"]))
                free, hit, worst = set(range(len(mine))), 0, 0.0
                for q in p["points"]:
                    best = min(((max(abs(mine[i][0] - q["x"]) / rx, abs(mine[i][1] - q["y"]) / ry), i) for i in free
                                if mine[i][2] == q["class"]), default=(9, None))
                    if best[0] <= 0.005:
                        free.discard(best[1]); hit += 1; worst = max(worst, best[0])
                return mine, hit, worst

            # the paper does not say which gene of a pair goes on which axis; our rule (second gene of the pair on x) gives
            # the published panel for 10 of the 12 pairs, so the other order is tried when ours does not fit
            tv = data[ds][type_]["top_values"][k]
            mine, hit, worst = match(tv)
            if hit < len(p["points"]):
                sw = {"x": tv["y"], "y": tv["x"], "class": tv["class"],
                      "pc_lines": [{"slope": 1 / l["slope"], "intercept": -l["intercept"] / l["slope"]} for l in tv["pc_lines"]]}
                m2, h2, w2 = match(sw)
                if h2 > hit:
                    tv, mine, hit, worst = sw, m2, h2, w2
                    swapped.append(f"{DS[ds]} {TY[type_]} pair {k + 1}")
            n = len(p["points"])
            fields.append(fld(f"pair {k + 1}: samples at the published positions (of {n})", str(n), hit))
            for line in p["pc_lines"]:
                mine_l = tv["pc_lines"][line["class"]]
                fields.append(fld(f"pair {k + 1}: slope of the dashed line, class {line['class']}", f"{line['slope']:.4g}",
                                  mine_l["slope"], tolerance={"rel": 0.01}))
            # draw: samples, dashed lines, the two margin strips with every sample again
            # right edge of the left strip and top edge of the bottom strip; one panel has no strip lines in the
            # PDF, so the sizes of the other panels are used there (14.9 and 11.66 points)
            sx = max((s[2] for s in p["strips_pt"] if s[2] < box[2] - 5), default=box[0] + 14.9)
            sy = min((s[1] for s in p["strips_pt"] if s[1] > box[1] + 5), default=box[3] - 11.66)
            mx_y = float(np.median([m["y_pt"] for m in p["margin_x"]])); my_x = float(np.median([m["x_pt"] for m in p["margin_y"]]))
            clear(ours_fr, d_ours, box)
            lim_x = sorted([ax["x"]["slope"] * sx + ax["x"]["intercept"], ax["x"]["limits"][1]])
            lim_y = sorted([ax["y"]["limits"][1], ax["y"]["slope"] * sy + ax["y"]["intercept"]])
            for cl in (0, 1):
                seg = clip_line(tv["pc_lines"][cl]["intercept"], tv["pc_lines"][cl]["slope"], lim_x[0], lim_x[1], lim_y[0], lim_y[1])
                if seg:
                    pts = [ours_fr.px(*to_pt(ax, *s)) for s in seg]
                    dashed(d_ours, pts, (RED, BLUE)[cl], 3)
                    dashed(d_over, pts, GREEN, 2)
            for u, v, cl in mine:
                xp, yp = to_pt(ax, u, v)
                if not (sx <= xp <= box[2] and box[1] <= yp <= sy):
                    outside_points += 1
                    continue
                marker(d_ours, *ours_fr.px(xp, yp), cl)
                cross(d_over, *over_fr.px(xp, yp))
            b = ours_fr.box_px(box); ix, iy = ours_fr.px(sx, sy)
            d_ours.line([(ix, b[1]), (ix, iy), (b[2], iy)], fill=BLACK, width=3)
            for u, v, cl in mine:                                          # no jitter in the strips of ours
                xp, yp = to_pt(ax, u, v)
                if sx <= xp <= box[2]:
                    marker(d_ours, *ours_fr.px(xp, mx_y), cl)
                if box[1] <= yp <= sy:
                    marker(d_ours, *ours_fr.px(my_x, yp), cl)
            facts[f"{fig}_{ds}_{k + 1}_worst"] = worst
        items[f"{fig}.{ds}"] = {"method": "values", "values": {"fields": fields, "tolerance": {"abs": 0}},
                                "layout": {"drawn_on_published": True},
                                "outputs": [f"figure-reproduction/output/{fig}_ours.png", f"figure-reproduction/output/{fig}_overlay.png"]}
    ours_fr.im.save(out / f"{fig}_ours.png"); over_fr.im.save(out / f"{fig}_overlay.png")
facts["scatter_points_outside"] = outside_points
facts["scatter_axes_swapped"] = swapped

# ---------------------------------------------------------------- Fig. 3: heat maps
ours_fr, over_fr = Frame("fig3"), Frame("fig3")
d_ours, d_over = ImageDraw.Draw(ours_fr.im), ImageDraw.Draw(over_fr.im)
heat_positions = {}
for ds, h in zip(DS, pub["fig3"]):
    hm = data[ds]["gap"]["heatmap"]
    G = np.array(h["grey"], float); S = np.array(hm["scores"], float)
    rows, L, I = h["rows_top_to_bottom"], hm["labels"], hm["ids"]
    # which of our 50 genes is each published row? Names first (a symbol or accession both sides print once) ...
    match = {}
    for r, nm in enumerate(rows):
        if rows.count(nm) == 1:
            c = [k for k in range(50) if (L[k] == nm and L.count(nm) == 1) or I[k] == nm]
            if len(c) == 1:
                match[r] = c[0]
    anchors = dict(match)
    grey = lambda s: 0.1 + 0.9 * s / S.max()                               # the scale ours is drawn with
    # ... then, for the rows whose name has changed since 2005, the gene whose scores with the named genes fit best
    ur = [r for r in range(50) if r not in match]; ug = [g for g in range(50) if g not in match.values()]
    pr = sorted(anchors); og = [anchors[r] for r in pr]
    cost = np.array([[np.sqrt(np.mean((G[r, pr] - grey(S[g, og])) ** 2)) for g in ug] for r in ur]) if ur else np.zeros((0, 0))
    fit_rms = []
    c = cost.copy()
    for _ in range(len(ur)):
        r, g = np.unravel_index(np.argmin(c), c.shape)
        match[ur[r]] = ug[g]; fit_rms.append(float(cost[r, g])); c[r, :] = np.inf; c[:, g] = np.inf
    perm = [match[r] for r in range(50)]                                   # published row -> our gene
    found = sum(1 for r in range(50) if r in anchors) + sum(1 for v in fit_rms if v < 0.05)
    ours_grey = grey(S[np.ix_(perm, perm)])
    cells_ok = int((np.abs(ours_grey - G) <= 0.05).sum())
    order = [g - 1 for g in hm["orders"]["package"]]                       # our rows, top to bottom
    same_pos = sum(1 for r in range(50) if order[r] == perm[r])
    items[f"fig3.{ds}"] = {"method": "values", "values": {"tolerance": {"abs": 0}, "fields": [
        fld("genes of the published map that are among our 50", "50", found),
        fld("cells with our grey within 0.05 of the published grey (of 2,500)", "2500", cells_ok),
        fld("rows in the published place (of 50)", "50", same_pos)]},
        "layout": {"drawn_on_published": True},
        "outputs": ["figure-reproduction/output/fig3_ours.png", "figure-reproduction/output/fig3_overlay.png"]}
    facts[f"fig3_{ds}_named"] = len(anchors); facts[f"fig3_{ds}_fit_rms_max"] = max(fit_rms) if fit_rms else 0.0
    facts[f"fig3_{ds}_grey_max_diff"] = float(np.abs(ours_grey - G).max())
    for alt, o in hm["orders"].items():
        facts[f"fig3_{ds}_order_{alt}"] = sum(1 for r in range(50) if o[r] - 1 == perm[r])
    heat_positions[ds] = {I[g]: r + 1 for r, g in enumerate(order)}
    # ours, in our order, in the published box
    x0, y0, x1, y1 = h["box_pt"]; w, hh = (x1 - x0) / 50, (y1 - y0) / 50
    mine = grey(S[np.ix_(order, order)])
    clear(ours_fr, d_ours, h["box_pt"])
    for r in range(50):
        for cidx in range(50):
            a = ours_fr.px(x0 + cidx * w, y0 + r * hh); b = ours_fr.px(x0 + (cidx + 1) * w, y0 + (r + 1) * hh)
            v = int(round(255 * min(1.0, max(0.0, mine[r, cidx]))))
            d_ours.rectangle([a[0], a[1], b[0] - 1, b[1] - 1], fill=(v, v, v))
            if abs(mine[r, cidx] - G[r, cidx]) > 0.05:
                d_over.rectangle([a[0], a[1], b[0] - 1, b[1] - 1], outline=MAGENTA, width=2)
    bb = ours_fr.box_px(h["box_pt"]); d_ours.rectangle(bb, outline=BLACK, width=3)
    d_over.rectangle(bb, outline=GREEN, width=2)
ours_fr.im.save(out / "fig3_ours.png"); over_fr.im.save(out / "fig3_overlay.png")

blk = pv["heatmap_block"]
pos = [heat_positions["colon"].get(acc) for _, acc in blk["genes"]]
pub_rows = pub["fig3"][0]["rows_top_to_bottom"]
block_fields = [fld(f"{sym}: row in the colon heat map", str(pub_rows.index(sym) + 1), pos[k]) for k, (sym, acc) in enumerate(blk["genes"])]
block_fields.append(fld("first row of the group", blk["first"], min(pos)))
block_fields.append(fld("last row of the group", blk["last"], max(pos)))
items["text.heatmap_block"] = {"method": "values", "values": {"fields": block_fields, "tolerance": {"abs": 0}}}
adjacent = sorted(pos) == list(range(min(pos), min(pos) + 6))

# ---------------------------------------------------------------- Fig. 5 and Table 3: the permutation null
ours_fr, over_fr = Frame("fig5"), Frame("fig5")
d_ours, d_over = ImageDraw.Draw(ours_fr.im), ImageDraw.Draw(over_fr.im)
q95 = {}
for h in pub["fig5"]:
    ds = "colon" if h["title"].startswith("Colon") else "brca1"
    type_ = "onoff" if "on/off" in h["title"] else "gap"
    key = f"{ds}_{type_}"
    R = data[ds][type_]; runs = R["runs"]; r1 = runs[0]
    q95[key] = [r["null_q95"] for r in runs]
    fields = []
    for k in range(3):
        fields.append(fld(f"dashed line {k + 1} (score of pair {k + 1})", f"{h['lines'][k]:.3f}", R["top"]["score"][k]))
    for k in range(3):
        fields.append(fld(f"tail.p of pair {k + 1}", pv["fig5_tail_p"][key][k], r1["tail_p_top3"][k], tolerance={"abs": 0},
                          noise={"runs": [r["tail_p_top3"][k] for r in runs]}))
    fields.append(fld("left end of the histogram (95% point of the null)", f"{h['bars'][0]['from']:.3f}", r1["null_q95"],
                      noise={"runs": q95[key]}))
    for k, b in enumerate(r1["hist_published_bins"]):
        fields.append(fld(f"bar {k + 1} ({b['from']:.3f} to {b['to']:.3f})", str(int(round(b["published"]))), b["ours"],
                          tolerance={"abs": 2}, noise={"runs": [r["hist_published_bins"][k]["ours"] for r in runs]}))
    items[f"fig5.{key}"] = {"method": "values", "values": {"fields": fields, "tolerance": {"printed": True}},
                            "layout": {"drawn_on_published": True},
                            "outputs": ["figure-reproduction/output/fig5_ours.png", "figure-reproduction/output/fig5_overlay.png"]}
    facts[f"tail_k_{key}"] = [int(round(v * R["runs"][0]["exceedance"]["expected"][4] / 1e-3)) for v in r1["tail_p_top3"]]
    # draw
    ax, box = h["axes"], h["box_pt"]
    clear(ours_fr, d_ours, box)        # the legend with the published tail.p goes too: ours are in the table of values
    for b in r1["hist_published_bins"]:
        (xa, yt), (xb, yb) = to_pt(ax, b["from"], b["ours"]), to_pt(ax, b["to"], 0)
        yt = max(yt, box[1])
        d_ours.rectangle(ours_fr.box_px([xa, yt, xb, yb]), outline=BLACK, width=3)
        d_over.rectangle(over_fr.box_px([xa, yt, xb, yb]), outline=GREEN, width=2)
    for k in (2, 1, 0):
        x, _ = to_pt(ax, R["top"]["score"][k], 0)
        if box[0] < x < box[2]:
            a, b = ours_fr.px(x, box[1]), ours_fr.px(x, box[3])
            dashed(d_ours, [(a[0], a[1] + 3), (b[0], b[1] - 3)], LINE3[k], 3)
            dashed(d_over, [(a[0], a[1] + 3), (b[0], b[1] - 3)], GREEN, 2, on=8, off=8)
    d_ours.rectangle(ours_fr.box_px(box), outline=BLACK, width=3)
    # Table 3
    ex = r1["exceedance"]; t3 = pv["table3"][key]
    fields = []
    for k, lev in enumerate(pv["table3"]["levels"]):
        fields.append(fld(f"pairs beyond the {lev} quantile", t3["n"][k], ex["n"][k], tolerance={"abs": 0},
                          noise={"runs": [r["exceedance"]["n"][k] for r in runs]}))
    for k, lev in enumerate(pv["table3"]["levels"]):
        if t3["oe"][k] is not None:
            fields.append(fld(f"observed over expected at {lev}", t3["oe"][k], num(ex["ratio"][k]),
                              noise={"runs": [num(r["exceedance"]["ratio"][k]) for r in runs]}))
    items[f"table3.{key}"] = {"method": "values", "values": {"fields": fields, "tolerance": {"printed": True}}}
ours_fr.im.save(out / "fig5_ours.png"); over_fr.im.save(out / "fig5_overlay.png")

# ---------------------------------------------------------------- Fig. 6: CorScor against predictive modelling
ours_fr, over_fr = Frame("fig6"), Frame("fig6")
d_ours, d_over = ImageDraw.Draw(ours_fr.im), ImageDraw.Draw(over_fr.im)
text_fields = []
for h in pub["fig6"]:
    ds = "colon" if h["title"].startswith("Colon") else "brca1"
    type_ = "onoff" if "on/off" in h["title"] else "gap"
    key = f"{ds}_{type_}"
    P = pred[ds][type_]
    fields = [fld("cor in the panel title", h["cor_text"] if len(h["cor_text"]) > 3 else pv["text_fig6_cor"][key], P["cor"]),
              fld("largest CorScor score (last label of the horizontal axis)", f"{max(h['x_tick_labels']):.2f}", P["corscor_max"])]
    if not (ds == "brca1" and type_ == "onoff"):      # there the last label printed (10.32) is not the top of the axis
        fields.append(fld("largest predictive score (last label of the vertical axis)", f"{max(h['y_tick_labels']):.2f}",
                          P["predictive_max_valid"]))
    items[f"fig6.{key}"] = {"method": "values", "values": {"fields": fields, "tolerance": {"printed": True}},
                            "layout": {"drawn_on_published": True},
                            "outputs": ["figure-reproduction/output/fig6_ours.png", "figure-reproduction/output/fig6_overlay.png"]}
    text_fields.append(fld(f"{DS[ds]}, {TY[type_]}", pv["text_fig6_cor"][key], P["cor"]))
    C = np.array(P["counts"], float)                                     # [corscor cell, predictive cell]
    Gp = np.array([[np.nan if v is None else v for v in r] for r in h["grey_top_to_bottom"]])
    dark_pub = 1 - np.nan_to_num(Gp, nan=1.0)
    mine_top = C.T[::-1]                                                 # rows top to bottom, columns left to right
    facts[f"fig6_{key}_cells_published"] = int((dark_pub > 0).sum()); facts[f"fig6_{key}_cells_ours"] = int((C > 0).sum())
    a_, b_ = dark_pub.ravel(), np.log1p(mine_top).ravel()
    def avg_rank(v):
        """Ranks with ties at their mean rank; argsort alone orders ties differently on different machines."""
        u, inv, cnt = np.unique(np.asarray(v, float), return_inverse=True, return_counts=True)
        return (np.cumsum(cnt) - (cnt - 1) / 2.0)[inv]

    ra, rb = avg_rank(a_), avg_rank(b_)
    facts[f"fig6_{key}_rank_correlation"] = float(np.corrcoef(ra, rb)[0, 1])
    x0, y0, x1, y1 = h["box_pt"]; w, hh = (x1 - x0) / 50, (y1 - y0) / 50
    d_ours.rectangle(ours_fr.box_px([x0, y0, x1, y1]), fill=WHITE)
    top = math.log1p(C.max())
    for r in range(50):
        for c in range(50):
            n = mine_top[r, c]
            if n > 0:
                v = int(round(255 * (1 - 0.9 * math.log1p(n) / top)))
                a = ours_fr.px(x0 + c * w, y0 + r * hh); b = ours_fr.px(x0 + (c + 1) * w, y0 + (r + 1) * hh)
                d_ours.rectangle([a[0], a[1], b[0] - 1, b[1] - 1], fill=(v, v, v))
                # the overlay: the edge of the region our pairs fill
                for dr, dc, edge in ((-1, 0, [a, (b[0], a[1])]), (1, 0, [(a[0], b[1]), b]), (0, -1, [a, (a[0], b[1])]), (0, 1, [(b[0], a[1]), b])):
                    rr, cc = r + dr, c + dc
                    if rr < 0 or rr > 49 or cc < 0 or cc > 49 or mine_top[rr, cc] == 0:
                        d_over.line(edge, fill=GREEN, width=2)
ours_fr.im.save(out / "fig6_ours.png"); over_fr.im.save(out / "fig6_overlay.png")
items["text.fig6_correlations"] = {"method": "values", "values": {"fields": text_fields, "tolerance": {"printed": True}}}

# ---------------------------------------------------------------- Fig. 7: the simulation
ours_fr, over_fr = Frame("fig7"), Frame("fig7")
d_ours, d_over = ImageDraw.Draw(ours_fr.im), ImageDraw.Draw(over_fr.im)
mean_auc = {}
for h in pub["fig7"]:
    type_ = "onoff" if "on/off" in h["title"] else "gap"
    runs = sim[type_]["runs"]
    fields = []
    for c in h["curves"]:
        lev, m = c["level"], c["method"]
        fields.append(fld(f"area under the curve, level {lev}/10, {'CorScor' if m == 'corscor' else 'logistic regression'}",
                          f"{c['auc']:.3f}", runs[0]["auc"][m][lev - 1], tolerance={"abs": 0.005},
                          noise={"runs": [r["auc"][m][lev - 1] for r in runs]}))
    items[f"fig7.{type_}"] = {"method": "values", "values": {"fields": fields, "tolerance": {"printed": True}},
                              "layout": {"drawn_on_published": True},
                              "outputs": ["figure-reproduction/output/fig7_ours.png", "figure-reproduction/output/fig7_overlay.png"]}
    mean_auc[type_] = {m: [float(np.mean([r["auc"][m][k] for r in runs])) for k in range(5)] for m in ("corscor", "logreg")}
    ax, box = h["axes"], h["box_pt"]
    clear(ours_fr, d_ours, box, keep=[h.get("legend_pt")])
    d_ours.line([ours_fr.px(*to_pt(ax, 0, 0)), ours_fr.px(*to_pt(ax, 1, 1))], fill=BLACK, width=3)
    for lev in range(5):
        for m in ("corscor", "logreg"):
            cv = runs[0]["curves"][m][lev]
            pts = [ours_fr.px(*to_pt(ax, f, t)) for f, t in zip(cv["fpf"], cv["tpf"])]
            if m == "corscor":
                d_ours.line(pts, fill=ROC[lev], width=3)
                d_over.line(pts, fill=GREEN, width=2)
            else:
                dashed(d_ours, pts, ROC[lev], 3, on=16, off=10)
                dashed(d_over, pts, MAGENTA, 2, on=16, off=10)
    d_ours.rectangle(ours_fr.box_px(box), outline=BLACK, width=3)
ours_fr.im.save(out / "fig7_ours.png"); over_fr.im.save(out / "fig7_overlay.png")
facts["mean_auc"] = mean_auc
for name in ("gap_shift_one", "gap_shift_along"):
    facts[name] = {m: [float(np.mean([r["auc"][m][k] for r in sim[name]["runs"]])) for k in range(5)] for m in ("corscor", "logreg")}

# ---------------------------------------------------------------- sentences of the text
tc, tb = timing["colon"], timing["brca1"]
tp = {"colon": timing["pred_colon"], "brca1": timing["pred_brca1"]}
fast = {"colon": tc, "brca1": tb}
tf = [fld(f"{DS[ds]}: one search over all pairs takes seconds (under a minute), with cor() as in the paper", "yes",
          "yes" if max(fast[ds]["seconds_all_pairs_gap"], fast[ds]["seconds_all_pairs_onoff"]) < 60 else "no") for ds in DS]
tf += [fld(f"{DS[ds]}: predictive modelling takes longer than CorScor, {TY[t]}", "yes",
           "yes" if tp[ds][f"seconds_{t}"] > fast[ds][f"seconds_all_pairs_{t}_fast"] else "no") for ds in DS for t in TY]
items["text.timing"] = {"method": "values", "values": {"fields": tf, "tolerance": {"abs": 0}}}
facts["timing"] = {"colon": tc, "brca1": tb, "pred_colon": tp["colon"], "pred_brca1": tp["brca1"]}
ratio = min(tp[ds][f"seconds_{t}"] / max(fast[ds][f"seconds_all_pairs_{t}_fast"], 1e-3) for ds in DS for t in TY)

ss = []
for t in TY:
    mine = [r[t]["null_q95"] for r in small["runs"]]
    ref = q95[f"brca1_{t}"][0]
    ss.append(fld(f"{TY[t]}: 95% point of the BRCA1 null above that of the colon null", "yes",
                  "yes" if ref > q95[f"colon_{t}"][0] else "no"))
    ss.append(fld(f"{TY[t]}: colon cut to 15 + 7 samples, 95% point of its null within 15% of BRCA1's (3 draws)", "yes",
                  "yes" if all(abs(v / ref - 1) < 0.15 for v in mine) else "no"))
    facts[f"small_q95_{t}"] = mine; facts[f"brca1_q95_{t}"] = ref; facts[f"colon_q95_{t}"] = q95[f"colon_{t}"][0]
items["text.sample_size"] = {"method": "values", "values": {"fields": ss, "tolerance": {"abs": 0}}}

# the paper's own arithmetic: each score from the correlations printed beside it, each ratio from its count
arith, misses = 0, []
for ds in DS:
    for k in range(3):
        r = {a: float(b) for a, b in pv["table1"][ds][k].items()}
        ok = abs(abs(r["rho0"] + r["rho1"] - 1.5 * r["rho"]) - r["S"]) <= 0.005 * 3.5 + 0.005 + 1e-9
        arith += ok; misses += [] if ok else [f"Table 1, {DS[ds]} pair {k + 1}"]
        r = {a: float(b) for a, b in pv["table2"][ds][k].items()}
        ok = abs(abs(r["rho1"] - r["rho0"]) - r["S"]) <= 0.005 * 2 + 0.005 + 1e-9
        arith += ok; misses += [] if ok else [f"Table 2, {DS[ds]} pair {k + 1}"]
n_arith = 12
for key in ("colon_gap", "colon_onoff", "brca1_gap", "brca1_onoff"):
    g = pv["table3"]["genes"][key.split("_")[0]]; N = g * (g - 1) / 2
    for k in range(1, 5):
        n_arith += 1
        q = float(pv["table3"]["levels"][k]); want = pv["table3"][key]["oe"][k]
        got = float(pv["table3"][key]["n"][k]) / (q * N)
        mant, e = want.split("e"); half = 0.5 * 10 ** (int(e) - len(mant.split(".")[1]))
        ok = abs(got - float(want)) <= half + 1e-9
        arith += ok; misses += [] if ok else [f"Table 3, {key.replace('_', ' ')} at {pv['table3']['levels'][k]}: {pv['table3'][key]['n'][k]} / {q * N:.1f} = {got:.3f}, printed {want}"]
items["text.arithmetic"] = {"method": "check", "check": {
    "passed": not misses, "detail": f"{arith} of {n_arith} values of Tables 1 to 3 follow from the paper's own numbers"
    + (": not " + "; ".join(misses) if misses else "")}}
facts["arith_ok"] = arith; facts["arith_n"] = n_arith; facts["arith_misses"] = "; ".join(misses)

# ---------------------------------------------------------------- Additional data file 3 (Golub)
G = data["golub"]
for t in TY:
    top, asked = G[t]["top"], G[t]["asked_pairs"]
    fields = []
    for k in range(12):
        want = pv["pairs"]["golub"][t][k]
        fields.append(fld(f"pair {k + 1}: genes", f"{want[0]}, {want[1]}", f"{max(top['gene1'][k], top['gene2'][k])}, {min(top['gene1'][k], top['gene2'][k])}"))
        fields.append(fld(f"genes {want[0]} and {want[1]}: score", pv["s3"][f"{t}_scores"][k], asked[k]["score"], tolerance={"printed": True}))
    items[f"s3.{t}_pairs"] = {"method": "values", "values": {"fields": fields, "tolerance": {"abs": 0}}}
    facts[f"s3_{t}_ranks"] = [a["rank"] for a in asked]
    runs = G[t]["runs"]; tab = pv["s3"][f"{t}_table"]
    fields = []
    for k, lev in enumerate(pv["table3"]["levels"]):
        fields.append(fld(f"pairs beyond the {lev} quantile", tab["n"][k], runs[0]["exceedance"]["n"][k], tolerance={"abs": 0},
                          noise={"runs": [r["exceedance"]["n"][k] for r in runs]}))
        if tab["fold"][k] is not None:
            fields.append(fld(f"fold advantage at {lev}", tab["fold"][k], num(runs[0]["exceedance"]["ratio"][k]),
                              noise={"runs": [num(r["exceedance"]["ratio"][k]) for r in runs]}))
    items[f"s3.{t}_table"] = {"method": "values", "values": {"fields": fields, "tolerance": {"printed": True}}}

# ---------------------------------------------------------------- code checks
g = [pred[ds][t]["glm_check"] for ds in DS for t in TY]
items["check.glm"] = {"method": "check", "check": {
    "passed": all(x["within_1e6"] == x["pairs"] for x in g),
    "detail": f"{sum(x['within_1e6'] for x in g)} of {sum(x['pairs'] for x in g)} logistic-regression scores equal stats::glm to 6 digits "
              "(a sample of pairs and the 100 most extreme of each data set and score)"}}
cd = datasets["colon"]["dettling_file"]
items["check.colon_data"] = {"method": "check", "check": {
    "passed": bool(cd["arrays_paired_one_to_one"] and cd["classes_equal"] and cd["max_abs_difference"] < 1e-5),
    "detail": f"our colon matrix equals the first author's own prepared file: largest difference {cd['max_abs_difference']:.1e} "
              f"over {cd['dims'][0]} x {cd['dims'][1]} values, classes equal"}}
items["check.fast_scores"] = {"method": "check", "check": {
    "passed": all(v["within_1e9"] for v in checks.values()),
    "detail": f"{sum(v['within_1e9'] for v in checks.values())} of {len(checks)} runs (2 data sets, 2 scores): the matrix-product scores of "
              f"all {sum(v['pairs'] for v in checks.values()) // 2:,} pairs equal the scores from stats::cor within 1e-9"}}

# ---------------------------------------------------------------- the paper's conclusions
def claim(cid, test, ok, detail):
    claims[cid] = {"test": test, "result": ok if isinstance(ok, str) else ("holds" if ok else "fails"), "detail": detail}


def separated(t, k):
    """The sum of the two within-class correlations is at least twice the overall one in size, or has the opposite sign."""
    w = t["rho0"][k] + t["rho1"][k]
    return w * t["rho"][k] < 0 or abs(w) >= 2 * abs(t["rho"][k])


t1 = [(k, data[ds]["gap"]["top"]) for ds in DS for k in range(3)]
ok = [t["rho0"][k] * t["rho1"][k] > 0 and separated(t, k) for k, t in t1]
claim("c1", "for the three best gap/substitution pairs of both data sets: the two within-class correlations have the same sign, and "
      "their sum is at least twice the correlation over all samples in size or has the opposite sign", all(ok), f"{sum(ok)} of 6 pairs")
ok = [data[ds]["onoff"]["top"]["rho0"][k] * data[ds]["onoff"]["top"]["rho1"][k] < 0 for ds in DS for k in range(3)]
claim("c2", "for the three best on/off pairs of both data sets: the two within-class correlations have opposite signs", all(ok),
      f"{sum(ok)} of 6 pairs")
r = {key: data[key.split("_")[0]][key.split("_")[1]]["runs"][0]["exceedance"] for key in ("colon_gap", "colon_onoff", "brca1_gap", "brca1_onoff")}
above = [num(r[key]["ratio"][k]) > 1 for key in ("colon_gap", "brca1_gap", "brca1_onoff") for k in range(1, 5)]
more = [r[f"{ds}_gap"]["n"][0] > r[f"{ds}_onoff"]["n"][0] for ds in DS]
claim("c3", "observed over expected above 1 at each of the four quantiles for colon G/S, BRCA1 G/S and BRCA1 O/O (the three the paper's "
      "Table 3 has above 1), and more pairs beyond the largest null score for G/S than for O/O in both data sets",
      all(above) and all(more), f"{sum(above)} of 12 ratios above 1; pairs beyond the largest null score, G/S against O/O: colon "
      f"{r['colon_gap']['n'][0]} against {r['colon_onoff']['n'][0]}, BRCA1 {r['brca1_gap']['n'][0]} against {r['brca1_onoff']['n'][0]}")
ok = [f["observed"] == "yes" for f in ss]
claim("c4", "the 95% point of the BRCA1 null is above the colon null's for both scores, and the colon data cut to BRCA1's 15 + 7 samples "
      "give a 95% point within 15% of BRCA1's in each of 3 draws", all(ok),
      "; ".join(f"{TY[t]}: colon {facts[f'colon_q95_{t}']:.3f}, BRCA1 {facts[f'brca1_q95_{t}']:.3f}, colon cut down "
                + ", ".join(f"{v:.3f}" for v in facts[f"small_q95_{t}"]) for t in TY))
cors = [pred[ds][t]["cor"] for ds in DS for t in TY]
tops = [pred[ds][t]["top100_corscor_in_predictive_top100"] for ds in DS for t in TY]
claim("c5", "in all four comparisons the correlation of the two scores is between 0 and 0.6, and fewer than half of CorScor's 100 best "
      "pairs are among the 100 best pairs by the predictive score", all(0 < c < 0.6 for c in cors) and all(v < 50 for v in tops),
      "correlations " + ", ".join(f"{c:.2f}" for c in cors) + "; of CorScor's 100 best pairs, " + ", ".join(str(v) for v in tops)
      + " are among the predictive 100 best (colon G/S, colon O/O, BRCA1 G/S, BRCA1 O/O)")
ga, oo = mean_auc["gap"], mean_auc["onoff"]
dg = [ga["logreg"][k] - ga["corscor"][k] for k in range(5)]; do = [abs(oo["logreg"][k] - oo["corscor"][k]) for k in range(5)]
claim("c6", "mean area under the curve over 20 simulations: in the gap/substitution case logistic regression is ahead by more than 0.05 "
      "at the two weakest levels and by less than 0.05 at the two strongest; in the on/off case the two differ by less than 0.05 at every level",
      dg[0] > 0.05 and dg[1] > 0.05 and dg[3] < 0.05 and dg[4] < 0.05 and all(v < 0.05 for v in do),
      "gap/substitution, logistic regression minus CorScor at levels 1 to 5: " + ", ".join(f"{v:.3f}" for v in dg)
      + "; on/off, largest difference " + f"{max(do):.3f}")
claim("c7", "time for all pairs on the machine of the run: the logistic-regression scores take more than 10 times as long as the CorScor "
      "scores, for both scores and both data sets (both in compiled code of the package)", ratio > 10,
      f"smallest ratio {ratio:.0f}; CorScor with cor() as in the paper: colon {tc['seconds_all_pairs_gap']:.1f} s, BRCA1 {tb['seconds_all_pairs_gap']:.1f} s "
      f"({tc['machine']})")
claim("c8", "the six genes the text names (GSN, ACTN1, SPARCL1, ITGA7, TPM1, COL6A2) lie in six adjacent rows of our colon heat map",
      adjacent, f"rows {', '.join(str(p) for p in pos)}")
gt = G["gap"]["top"]; go = G["onoff"]["top"]
ok_g = [separated(gt, k) for k in range(12)]; ok_o = [go["rho0"][k] * go["rho1"][k] < 0 for k in range(12)]
ok_n = [num(G[t]["runs"][0]["exceedance"]["ratio"][k]) > 1 for t in TY for k in range(1, 5)]
claim("c9", "in the data of the additional files: for the 12 best gap/substitution pairs the sum of the two within-class correlations is "
      "at least twice the correlation over all samples in size or has the opposite sign, the 12 best on/off pairs have within-class "
      "correlations of opposite signs, and observed over expected is above 1 at every quantile for both scores. Only the Golub data "
      "(file 3) could be run; files 1, 2 and 4 were not, so the result can be 'holds in part' at most",
      "partly" if (all(ok_g) and all(ok_o) and all(ok_n)) else "fails", f"Golub: gap/substitution {sum(ok_g)} of 12 pairs, "
      f"on/off opposite signs in {sum(ok_o)} of 12 pairs, ratios above 1: {sum(ok_n)} of 8; 1 of 4 data sets run")

# numbers the prose quotes
for key in ("colon_gap", "colon_onoff", "brca1_gap", "brca1_onoff"):
    ds, t = key.split("_")
    facts[f"n_{key}"] = [[rr["exceedance"]["n"][k] for rr in data[ds][t]["runs"]] for k in range(5)]
    facts[f"cor_{key}"] = pred[ds][t]["cor"]; facts[f"cor30_{key}"] = pred[ds][t]["limit30"]["cor"]
    facts[f"notconv_{key}"] = pred[ds][t]["not_converged"]; facts[f"cor_valid_{key}"] = pred[ds][t]["cor_without_not_converged"]
    facts[f"pmax_{key}"] = pred[ds][t]["predictive_max_valid"]; facts[f"outside_{key}"] = pred[ds][t]["outside_published_axes"]
facts["golub_onoff_top"] = [G["onoff"]["top"]["score"][0], G["onoff"]["top"]["gene1"][0], G["onoff"]["top"]["gene2"][0]]
facts["scatter_axes_swapped_text"] = " and ".join(swapped)
for word in ("holds", "partly", "fails"):
    facts[f"claims_{word}"] = sum(c["result"] == word for c in claims.values())
facts["claims_n"] = len(claims)
facts["s3_onoff_higher"] = facts["s3_onoff_ranks"][0] - 1
json.dump({"items": items, "claims": claims, "facts": facts}, open(out / "comparison.json", "w"), indent=1)
for k, v in items.items():
    if v["method"] == "values":
        print(f"{k}: {len(v['values']['fields'])} fields")
    else:
        print(f"{k}: {v['check']['passed']} {v['check']['detail']}")
for k, v in claims.items():
    print(k, v["result"], "|", v["detail"])
