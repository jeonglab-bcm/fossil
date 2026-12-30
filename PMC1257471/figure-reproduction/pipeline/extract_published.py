#!/usr/bin/env python3
"""Read every plotted value out of the article's vector figures (the PDF holds them as drawings, not images).

  extract_published.py ARTICLE.pdf OUT.json

Figs 2 and 4: each sample of each scatterplot (x, y, class) and the two dashed lines.
Fig. 3: the 50 gene symbols of each heat map in drawn order and the grey of each of the 2,500 cells.
Fig. 5: the histogram bars, the three dashed lines and the printed tail.p of each panel.
Fig. 6: the grey of each cell of the four 50 x 50 density plots and the correlation in each title.
Fig. 7: the vertices of every ROC curve.
Axes are mapped from the tick marks and the printed tick labels only; the residual of each fit is kept.
"""
import json
import sys

from pdfvec import close, fit_axis, load_page, numeric_labels, segments

BLUE = (0.019, 0.313, 0.640)
RED = (0.941, 0.300, 0.158)
DARK = (0.137, 0.122, 0.125)


def lum(c):
    return sum(c) / 3.0


def axis_maps(page, box, tick_owner=None):
    """Tick fits for the axes of the plot box [x0, y0, x1, y1]: ticks are short strokes just outside it."""
    x0, y0, x1, y1 = box
    xt, yt = [], []
    for d in page["drawings"]:
        if d["type"] != "s":
            continue
        for a, b in segments(d):
            if abs(a[0] - b[0]) < 0.01 and 2 < abs(a[1] - b[1]) < 7 and x0 - 1 <= a[0] <= x1 + 1 \
                    and min(a[1], b[1]) >= y1 - 0.6 and max(a[1], b[1]) <= y1 + 8:
                xt.append(a[0])
            if abs(a[1] - b[1]) < 0.01 and 2 < abs(a[0] - b[0]) < 7 and y0 - 1 <= a[1] <= y1 + 1 \
                    and max(a[0], b[0]) <= x0 + 0.6 and min(a[0], b[0]) >= x0 - 8:
                yt.append(a[1])
    xt, yt = sorted(set(round(t, 3) for t in xt)), sorted(set(round(t, 3) for t in yt))
    labs = numeric_labels(page["spans"])
    xl = [(l["cx"], l["value"]) for l in labs if y1 + 4 < l["cy"] < y1 + 20 and x0 - 12 < l["cx"] < x1 + 12]
    yl = [(l["cy"], l["value"]) for l in labs if x0 - 30 < l["cx"] < x0 - 3 and y0 - 6 < l["cy"] < y1 + 6]
    sx, ix, rx, nx = fit_axis(xt, xl)
    sy, iy, ry, ny = fit_axis(yt, yl)
    return {"x": {"slope": sx, "intercept": ix, "residual": rx, "labelled_ticks": nx, "ticks": [sx * t + ix for t in xt],
                  "limits": [sx * x0 + ix, sx * x1 + ix]},
            "y": {"slope": sy, "intercept": iy, "residual": ry, "labelled_ticks": ny, "ticks": [sy * t + iy for t in yt],
                  "limits": [sy * y1 + iy, sy * y0 + iy]}}


def to_data(ax, x, y):
    return ax["x"]["slope"] * x + ax["x"]["intercept"], ax["y"]["slope"] * y + ax["y"]["intercept"]


def inside(rect, box, pad=0.5):
    return rect[0] >= box[0] - pad and rect[2] <= box[2] + pad and rect[1] >= box[1] - pad and rect[3] <= box[3] + pad


def markers(d):
    """Centres of the markers in one drawing: filled triangles (class 1) or stroked circles (class 0)."""
    out = []
    if d["type"] == "f" and close(d["fill"], BLUE) and len(d["items"]) == 3 and d["items"][0][0] == "l":
        pts = [it[1] for it in d["items"]]
        out.append((sum(p[0] for p in pts) / 3, sum(p[1] for p in pts) / 3, 1))
    elif d["type"] == "s" and close(d["color"], RED) and d["items"][0][0] == "c":
        its = d["items"]
        for k in range(0, len(its), 4):
            xs = [p[0] for it in its[k:k + 4] for p in (it[1], it[4])]
            ys = [p[1] for it in its[k:k + 4] for p in (it[1], it[4])]
            out.append(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, 0))
    return out


def scatter_page(page, top, bottom):
    """The scatterplot panels between two page heights, in reading order."""
    found = {}
    for d in page["drawings"]:
        if d["type"] == "s" and len(d["items"]) >= 1 and d["items"][-1][0] == "re":
            r = d["items"][-1][1]
            if top < r[1] < bottom and 100 < r[2] - r[0] < 130 and 80 < r[3] - r[1] < 100:
                found.setdefault((round(r[0]), round(r[1])), {"box": r, "at": []})["at"].append(d["i"])
    boxes = sorted(found.values(), key=lambda f: (round(f["box"][1] / 20), f["box"][0]))
    starts = sorted(f["at"][0] for f in boxes) + [10 ** 9]
    panels = []
    for f in boxes:
        box, first, second = f["box"], f["at"][0], f["at"][-1]
        nxt = min(s for s in starts if s > first)
        ax = axis_maps(page, box)
        # each panel is drawn as: box and axes, the samples, the two dashed lines, two white strips for the margins,
        # the box again, the samples once more in each margin strip
        whites = [d["i"] for d in page["drawings"] if first < d["i"] < second and d["type"] == "f" and d["fill"]
                  and min(d["fill"]) > 0.99]
        first_white = min(whites)
        pts, mx, my = [], [], []
        for d in page["drawings"]:
            if not (first < d["i"] < nxt) or not inside(d["rect"], box, pad=1.0):
                continue
            for x, y, cls in markers(d):
                vx, vy = to_data(ax, x, y)
                if d["i"] < first_white:
                    pts.append({"x": vx, "y": vy, "class": cls})
                elif d["i"] > second and y > box[3] - 12:
                    mx.append({"x": vx, "class": cls, "y_pt": y})
                elif d["i"] > second:
                    my.append({"y": vy, "class": cls, "x_pt": x})
        lines = []
        for d in page["drawings"]:
            if d["type"] == "s" and d["dashes"] not in (None, "[] 0") and len(d["items"]) == 1 and d["items"][0][0] == "l" \
                    and first_white - 3 <= d["i"] < first_white:
                a, b = d["items"][0][1], d["items"][0][2]
                (xa, ya), (xb, yb) = to_data(ax, *a), to_data(ax, *b)
                lines.append({"class": 1 if close(d["color"], BLUE) else 0, "slope": (yb - ya) / (xb - xa),
                              "at_x": xa, "y": ya})
        title = [s for s in page["spans"] if box[1] - 24 < s["bbox"][1] < box[1] - 8 and box[0] - 10 < s["bbox"][0] < box[2]]
        xlab = [s["text"] for s in page["spans"] if s["text"].startswith("Gene symbol") and abs(s["dir"][0]) > 0.5
                and box[3] + 12 < s["bbox"][1] < box[3] + 32 and box[0] - 20 < (s["bbox"][0] + s["bbox"][2]) / 2 < box[2]]
        ylab = [s["text"] for s in page["spans"] if s["text"].startswith("Gene symbol") and abs(s["dir"][0]) < 0.5
                and box[0] - 35 < s["bbox"][0] < box[0] - 10 and box[1] - 10 < (s["bbox"][1] + s["bbox"][3]) / 2 < box[3] + 10]
        strips = [d["rect"] for d in page["drawings"] if d["i"] in whites and inside(d["rect"], box, 1.0)
                  and (d["rect"][2] - d["rect"][0]) * (d["rect"][3] - d["rect"][1]) < 0.5 * (box[2] - box[0]) * (box[3] - box[1])]
        panels.append({"strips_pt": strips, "title": " ".join(s["text"] for s in sorted(title, key=lambda s: s["bbox"][0])).replace(" :", ":"),
                       "gene_x": xlab[0].split(": ")[1] if xlab else None, "gene_y": ylab[0].split(": ")[1] if ylab else None,
                       "box_pt": box, "axes": ax, "points": pts, "margin_x": mx, "margin_y": my, "pc_lines": lines})
    return panels


def grid_cells(page, x0, y0, x1, y1, nx=50, ny=50):
    """Grey of each cell of an nx x ny grid over a box, from the filled rectangles drawn there (later ones on top).
    Row 0 is the top row. A cell with no rectangle is None."""
    fills = [d for d in page["drawings"] if d["type"] == "f" and d["fill"] is not None and d["items"][0][0] == "re"
             and d["rect"][0] >= x0 - 0.3 and d["rect"][2] <= x1 + 0.3 and d["rect"][1] >= y0 - 0.3 and d["rect"][3] <= y1 + 0.3]
    w, h = (x1 - x0) / nx, (y1 - y0) / ny
    grid = [[None] * nx for _ in range(ny)]
    for d in fills:
        r = d["rect"]
        for j in range(ny):
            cy = y0 + (j + 0.5) * h
            if not (r[1] <= cy <= r[3]):
                continue
            for i in range(nx):
                cx = x0 + (i + 0.5) * w
                if r[0] <= cx <= r[2]:
                    grid[j][i] = round(lum(d["fill"]), 4)
    return grid


def heatmaps(page):
    out = []
    boxes = sorted((d["items"][0][1] for d in page["drawings"] if d["type"] == "s" and len(d["items"]) == 1
                    and d["items"][0][0] == "re" and d["rect"][2] - d["rect"][0] > 150), key=lambda b: b[0])
    titles = sorted((s for s in page["spans"] if "gap/substitution scores" in s["text"]), key=lambda s: s["bbox"][0])
    for k, box in enumerate(boxes):
        x0, y0, x1, y1 = box
        h, w = (y1 - y0) / 50, (x1 - x0) / 50
        rows, cols = [None] * 50, [None] * 50
        for s in page["spans"]:
            b = s["bbox"]
            cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            if abs(s["dir"][0]) > 0.5 and x0 - 60 < b[2] < x0 and y0 - 2 < cy < y1 + 2:
                rows[min(49, max(0, int((cy - y0) / h)))] = s["text"]
            if abs(s["dir"][0]) < 0.5 and y1 < b[1] < y1 + 30 and x0 - 2 < cx < x1 + 2:
                cols[min(49, max(0, int((cx - x0) / w)))] = s["text"]
        out.append({"title": ("Colon" if k == 0 else "BRCA1") + ": gap/substitution scores", "box_pt": box,
                    "rows_top_to_bottom": rows, "columns_left_to_right": cols, "grey": grid_cells(page, x0, y0, x1, y1)})
    return out


def histograms(page):
    out = []
    boxes = sorted((d["items"][0][1] for d in page["drawings"] if d["type"] == "s" and len(d["items"]) == 1
                    and d["items"][0][0] == "re" and d["rect"][2] - d["rect"][0] > 70), key=lambda b: (round(b[1] / 20), b[0]))
    names = ["Colon: substitution", "Colon: on/off", "BRCA1: substitution", "BRCA1: on/off"]
    order = [(0.87, 0.08, 0.17), (0.0, 0.5, 0.21), (0.24, 0.13, 0.51)]  # red, green, blue: pairs 1, 2, 3 of the legend
    for name, box in zip(names, boxes):
        ax = axis_maps(page, box)
        bars = []
        for d in page["drawings"]:
            if d["type"] == "s" and inside(d["rect"], box) and len(d["items"]) > 1 and d["items"][0][0] == "re":
                for it in d["items"]:
                    if it[0] != "re":
                        continue  # a bar too low to have a height is stored as lines
                    r = it[1]
                    xa, top = to_data(ax, r[0], r[1])
                    xb, base = to_data(ax, r[2], r[3])
                    bars.append({"from": xa, "to": xb, "count": top - base})
        lines = {}
        for d in page["drawings"]:
            if d["type"] == "s" and d["dashes"] not in (None, "[] 0") and len(d["items"]) == 1 and inside(d["rect"], box) \
                    and abs(d["rect"][2] - d["rect"][0]) < 0.01:
                for k, c in enumerate(order):
                    if close(d["color"], c, 0.05):
                        lines[k] = to_data(ax, d["rect"][0], box[3])[0]
        tails = sorted((s for s in page["spans"] if s["text"].startswith("tail.p") and inside(s["bbox"], box, 2)),
                       key=lambda s: s["bbox"][1])
        out.append({"title": name, "box_pt": box, "axes": ax, "bars": sorted(bars, key=lambda b: b["from"]),
                    "tail_text_pt": [s["bbox"] for s in tails],
                    "legend_pt": next((d["rect"] for d in page["drawings"] if d["items"][0][0] == "re" and len(d["items"]) == 1
                                       and d["rect"][0] > box[0] + 1 and d["rect"][2] < box[2] - 1 and d["rect"][1] > box[1] + 1
                                       and d["rect"][3] < box[3] - 1 and d["rect"][3] - d["rect"][1] > 12), None),
                    "lines": [lines.get(k) for k in range(3)], "tail_p_text": [s["text"].split("= ")[1] for s in tails]})
    return out


def densities(page):
    out = []
    axes = sorted((d for d in page["drawings"] if d["type"] == "s" and len(d["items"]) >= 9 and close(d["color"], DARK)),
                  key=lambda d: (round(d["rect"][1] / 30), d["rect"][0]))
    titles = [s["text"] for s in page["spans"] if "cor=" in s["text"]]
    cors = sorted(((s["bbox"][1], s["bbox"][0], s["text"]) for s in page["spans"] if "cor=" in s["text"]),
                  key=lambda t: (round(t[0] / 30), t[1]))
    names = ["Colon: substitution", "Colon: on/off", "BRCA1: substitution", "BRCA1: on/off"]
    for name, d, c in zip(names, axes, cors):
        segs = segments(d)
        xt = sorted(a[0] for a, b in segs if abs(a[0] - b[0]) < 0.01 and abs(a[1] - b[1]) < 4)
        yt = sorted(a[1] for a, b in segs if abs(a[1] - b[1]) < 0.01 and abs(a[0] - b[0]) < 4)
        wx, wy = (xt[-1] - xt[0]) / 49, (yt[-1] - yt[0]) / 49   # ticks sit on the centres of cells 1 and 50
        x0, x1, y0, y1 = xt[0] - wx / 2, xt[-1] + wx / 2, yt[0] - wy / 2, yt[-1] + wy / 2
        labs = numeric_labels(page["spans"])
        xl = sorted(l["value"] for l in labs if y1 + 2 < l["cy"] < y1 + 14 and x0 - 8 < l["cx"] < x1 + 8)
        yl = sorted(l["value"] for l in labs if x0 - 22 < l["cx"] < x0 - 2 and y0 - 6 < l["cy"] < y1 + 6)
        out.append({"title": name, "cor_text": c[2].split("cor=")[1], "box_pt": [x0, y0, x1, y1],
                    "x_tick_labels": xl, "y_tick_labels": yl, "grey_top_to_bottom": grid_cells(page, x0, y0, x1, y1)})
    return out


def roc_area(xy):
    return abs(sum((xy[i + 1][0] - xy[i][0]) * (xy[i + 1][1] + xy[i][1]) / 2 for i in range(len(xy) - 1)))


def roc_curves(page):
    out = []
    boxes = sorted((d["rect"] for d in page["drawings"] if d["type"] == "s" and len(d["items"]) == 3
                    and close(d["color"], (0, 0, 0)) and d["rect"][2] - d["rect"][0] > 60), key=lambda b: b[0])
    uniq = []
    for b in boxes:
        if not any(abs(b[0] - u[0]) < 1 for u in uniq):
            uniq.append(b)
    # yellow is the weakest level and black the strongest (the legend of the figure). The order of the two reds
    # is not stated: the darker one has the smaller area under all four of its curves, so it is level 3.
    levels = [((0.95, 0.94, 0.07), 1), ((0.94, 0.72, 0.01), 2), ((0.56, 0.16, 0.14), 3), ((0.66, 0.29, 0.27), 4), ((0.0, 0.0, 0.0), 5)]
    for name, box in zip(["Simulation: gap/substitution", "Simulation: on/off"], uniq):
        ax = axis_maps(page, box)
        curves = []
        for d in page["drawings"]:
            if d["type"] != "s" or not inside(d["rect"], box, 1.0) or len(d["items"]) < 2 or d["items"][0][0] != "l":
                continue
            if d["rect"][2] - d["rect"][0] < 60:
                continue
            for c, lev in levels:
                if close(d["color"], c, 0.03):
                    its = [it for it in d["items"] if it[0] == "l"]
                    pts = [its[0][1]] + [it[2] for it in its]
                    xy = [to_data(ax, *p) for p in pts]
                    if lev == 5 and len(xy) == 2:
                        continue  # the diagonal
                    curves.append({"level": lev, "method": "logreg" if d["dashes"] not in (None, "[] 0") else "corscor",
                                   "at": d["i"], "xy": xy})
        # a long curve is split over several drawings: join the pieces of one level and method in drawing order
        joined = {}
        for c in sorted(curves, key=lambda c: c["at"]):
            joined.setdefault((c["level"], c["method"]), []).extend(c["xy"])
        for k, v in joined.items():
            # the black solid path goes on into the diagonal and the legend: a curve ends when it reaches (0, 0)
            end = next((i for i, q in enumerate(v) if abs(q[0]) < 0.004 and abs(q[1]) < 0.004), len(v) - 1)
            joined[k] = [[1.0, 1.0]] + [list(q) for q in v[:end + 1]]
        legend = [d["rect"] for d in page["drawings"] if d["items"][0][0] == "re" and d["rect"][0] > box[0] + 1
                  and d["rect"][2] < box[2] - 1 and d["rect"][1] > box[1] + 1 and d["rect"][3] < box[3] - 1]
        out.append({"title": name, "box_pt": box, "axes": ax, "legend_pt": legend[0] if legend else None,
                    "curves": [{"level": k[0], "method": k[1], "xy": v, "auc": roc_area(v)}
                               for k, v in sorted(joined.items())]})
    return out


def main():
    pdf, out = sys.argv[1], sys.argv[2]
    res = {}
    res["fig2"] = scatter_page(load_page(pdf, 3), 80, 400)
    res["fig4"] = scatter_page(load_page(pdf, 5), 80, 480)
    res["fig3"] = heatmaps(load_page(pdf, 4))
    res["fig5"] = histograms(load_page(pdf, 6))
    res["fig6"] = densities(load_page(pdf, 7))
    res["fig7"] = roc_curves(load_page(pdf, 8))
    # the part of each page that holds the figure, for the pictures in published/ (points, PDF page coordinates)
    def clip(panels, left=42, top=26, right=10, bottom=34):
        b = [p["box_pt"] for p in panels]
        return [min(x[0] for x in b) - left, min(x[1] for x in b) - top, max(x[2] for x in b) + right, max(x[3] for x in b) + bottom]
    res["pages"] = {"fig2": {"page": 3, "clip_pt": clip(res["fig2"])}, "fig3": {"page": 4, "clip_pt": clip(res["fig3"], 62, 20, 10, 62)},
                    "fig4": {"page": 5, "clip_pt": clip(res["fig4"])}, "fig5": {"page": 6, "clip_pt": clip(res["fig5"])},
                    "fig6": {"page": 7, "clip_pt": clip(res["fig6"], 42, 34, 10, 34)}, "fig7": {"page": 8, "clip_pt": clip(res["fig7"])}}
    json.dump(res, open(out, "w"), indent=1)
    for h in res["fig3"]:
        print("fig3", h["title"], sum(v is not None for r in h["grey"] for v in r), h["rows_top_to_bottom"][:3],
              h["rows_top_to_bottom"] == h["columns_left_to_right"], sum(r is None for r in h["rows_top_to_bottom"]))
    for h in res["fig5"]:
        print("fig5", h["title"], len(h["bars"]), [round(b["count"]) for b in h["bars"][:4]], round(h["bars"][0]["from"], 3),
              [round(v, 3) for v in h["lines"]], h["tail_p_text"])
    for h in res["fig6"]:
        print("fig6", h["title"], h["cor_text"], h["x_tick_labels"], h["y_tick_labels"],
              sum(v is not None for r in h["grey_top_to_bottom"] for v in r))
    for h in res["fig7"]:
        print("fig7", h["title"], [(c["level"], c["method"][:1], len(c["xy"]), round(c["auc"], 3)) for c in h["curves"]])
    for k in ("fig2", "fig4"):
        for p in res[k]:
            print(k, p["title"], "|", p["gene_x"], p["gene_y"], len(p["points"]), len(p["margin_x"]), len(p["margin_y"]),
                  len(p["pc_lines"]), "resid %.3g %.3g" % (p["axes"]["x"]["residual"], p["axes"]["y"]["residual"]),
                  [round(v, 3) for v in p["axes"]["x"]["limits"] + p["axes"]["y"]["limits"]])


if __name__ == "__main__":
    main()
