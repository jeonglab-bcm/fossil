"""Read the published values out of the paper's PDF, whose figures are vector drawings.

usage: read_published.py PAPER.pdf OUT.json [--render DIR]

Figures 1, 4 and 6 are R base graphics: every plotted point is a small filled circle, every curve
a polyline, and every axis a line with tick marks. The pixel-to-data map of each axis is the
straight line through its tick marks and the printed tick labels (the residual of that fit is
recorded). Nothing inside a panel is fitted.

--render DIR writes the figure crops (the published pictures used for comparison) at 300 dpi.
The committed copies in ../published were made that way.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frames import DPI, PANELS  # noqa: E402

# crop box of each whole figure in PDF points (the panels are found inside it)
CROPS = {"fig1": (3, (57.2, 87.3, 555.2, 269.3)), "fig4": (6, (54.4, 499.2, 552.4, 682.2)),
         "fig6": (9, (57.2, 87.3, 555.2, 394.3))}
BLACK = (0.137, 0.122, 0.125)
COLOURS = {"standard": (0.137, 0.122, 0.125), "pairwise": (0.03, 0.69, 0.3),
           "latent": (0.02, 0.31, 0.64), "frequentist": (0.94, 0.3, 0.16)}


def near(c, ref, tol=0.03):
    return c is not None and all(abs(a - b) <= tol for a, b in zip(c, ref))


def fit_axis(pos, values):
    """Least squares line value = a + b * pos through the tick marks; returns (a, b, residual)."""
    pos, values = np.asarray(pos, float), np.asarray(values, float)
    b, a = np.polyfit(pos, values, 1)
    res = float(np.abs(a + b * pos - values).max())
    return float(a), float(b), res


def ticks(drawings, panel):
    """Tick positions of a panel: short lines just outside its box. Returns (x ticks, y ticks)."""
    x0, y0, x1, y1 = panel
    xs, ys = set(), set()
    for d in drawings:
        if d["type"] != "s":
            continue
        for it in d["items"]:
            if it[0] != "l":
                continue
            p, q = it[1], it[2]
            if abs(p.x - q.x) < 0.01 and 1.0 < abs(p.y - q.y) < 6.0 and min(p.y, q.y) >= y1 - 0.5 \
                    and max(p.y, q.y) < y1 + 7 and x0 - 1 <= p.x <= x1 + 1:
                xs.add(round(p.x, 3))
            if abs(p.y - q.y) < 0.01 and 1.0 < abs(p.x - q.x) < 6.0 and max(p.x, q.x) <= x0 + 0.5 \
                    and min(p.x, q.x) > x0 - 7 and y0 - 1 <= p.y <= y1 + 1:
                ys.add(round(p.y, 3))
    return sorted(xs), sorted(ys, reverse=True)


def panels(drawings, clip):
    """Panel boxes (stroked rectangles) inside clip, left to right, top to bottom."""
    out = []
    for d in drawings:
        if d["type"] != "s":
            continue
        for it in d["items"]:
            if it[0] == "re" and it[1].width > 60 and it[1].height > 60:
                r = it[1]
                if clip[0] <= r.x0 and r.x1 <= clip[2] and clip[1] <= r.y0 and r.y1 <= clip[3]:
                    out.append((r.x0, r.y0, r.x1, r.y1))
    return sorted(set(out), key=lambda r: (round(r[1] / 50), r[0]))


def discs(drawings, panel):
    """Centres of the plotted points inside a panel: filled paths of four Bezier arcs. Points
    that coincide are all kept."""
    x0, y0, x1, y1 = panel
    pts = []
    for d in drawings:
        its = d["items"]
        if d["type"] not in ("f", "fs") or len(its) != 4 or any(i[0] != "c" for i in its):
            continue
        r = d["rect"]
        if r.width > 2 or r.height > 2:
            continue
        cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
        if x0 <= cx <= x1 and y0 <= cy <= y1:
            pts.append((cx, cy))
    return np.array(pts)


def scatter_panel(drawings, panel, xvals, yvals, key, n_expected=None):
    xt, yt = ticks(drawings, panel)
    ax = fit_axis(xt, xvals)
    ay = fit_axis(yt, yvals)
    pts = discs(drawings, panel)
    return {
        "box_pt": [round(v, 3) for v in panel],
        "x_axis": {"ticks_pt": xt, "values": list(xvals), "a": ax[0], "b": ax[1], "residual": ax[2]},
        "y_axis": {"ticks_pt": yt, "values": list(yvals), "a": ay[0], "b": ay[1], "residual": ay[2]},
        "points_pt": [[float(x), float(y)] for x, y in pts],
        "points": [[round(ax[0] + ax[1] * x, 5), round(ay[0] + ay[1] * y, 5)] for x, y in pts],
        "n_points": int(len(pts)),
    }


def read_fig1(page):
    dr = page.get_drawings()
    clip = CROPS["fig1"][1]
    pa, pc = panels(dr, clip)
    f = {"a": scatter_panel(dr, pa, np.arange(0, 1.01, 0.2), np.arange(0, 1.01, 0.2), "a"),
         "c": scatter_panel(dr, pc, np.arange(0, 1.01, 0.2), np.arange(0, 1.01, 0.2), "c")}
    # panel (b): a histogram without a box. Bars are stroked rectangles; the y ticks are the short
    # lines left of the bars, labelled 0, 50, 100, 150, 200.
    bars, yt = [], set()
    for d in dr:
        if d["type"] != "s":
            continue
        for it in d["items"]:
            if it[0] == "re" and 255 < it[1].x0 < 380 and it[1].width < 13 and it[1].height < 125:
                bars.append(it[1])
            if it[0] == "l" and abs(it[1].y - it[2].y) < 0.01 and 255 < min(it[1].x, it[2].x) < 259 \
                    and abs(it[1].x - it[2].x) < 4:
                yt.add(round(it[1].y, 3))
    yt = sorted(yt, reverse=True)
    ay = fit_axis(yt, [0, 50, 100, 150, 200])
    bars = sorted(bars, key=lambda r: r.x0)
    xt = sorted(set([round(b.x0, 3) for b in bars] + [round(bars[-1].x1, 3)]))
    ax = fit_axis(xt, np.linspace(0, 1, len(xt)))
    f["b"] = {
        "x_axis": {"ticks_pt": xt, "values": [round(v, 2) for v in np.linspace(0, 1, len(xt))],
                   "a": ax[0], "b": ax[1], "residual": ax[2]},
        "y_axis": {"ticks_pt": yt, "values": [0, 50, 100, 150, 200], "a": ay[0], "b": ay[1], "residual": ay[2]},
        "bars_pt": [[round(b.x0, 3), round(b.y0, 3), round(b.x1, 3), round(b.y1, 3)] for b in bars],
        "counts": [int(round(ay[0] + ay[1] * b.y0)) for b in bars],
        "counts_raw": [round(ay[0] + ay[1] * b.y0, 2) for b in bars],
    }
    return f


def read_fig4(page):
    dr = page.get_drawings()
    out = {}
    for key, panel in zip("abc", panels(dr, CROPS["fig4"][1])):
        out[key] = scatter_panel(dr, panel, np.arange(0, 0.81, 0.2), np.arange(0, 1.01, 0.2), key)
    return out


def read_fig6(page):
    dr = page.get_drawings()
    boxes = panels(dr, CROPS["fig6"][1])
    gammas = ["2.5", "1.5", "0.5"]
    out = {}
    for row, name in ((0, "a"), (1, "b")):
        for col in range(3):
            panel = boxes[row * 3 + col]
            xt, yt = ticks(dr, panel)
            if name == "a":
                ax = fit_axis(xt, np.arange(0, 1.01, 0.2))
                xv = list(np.arange(0, 1.01, 0.2))
            else:
                ax = fit_axis(xt, np.arange(0, 101, 20))
                xv = list(range(0, 101, 20))
            yv = list(np.arange(0, 1.01, 0.2))[-len(yt):] if len(yt) < 6 else list(np.arange(0, 1.01, 0.2))
            ay = fit_axis(yt, yv)
            curves = {}
            for d in dr:
                if d["type"] != "s" or abs((d.get("width") or 0) - 1.0) > 0.2 or len(d["items"]) < 50:
                    continue
                r = d["rect"]
                if not (panel[0] - 1 <= r.x0 <= panel[2] and panel[1] - 1 <= r.y0 <= panel[3]):
                    continue
                method = next((m for m, c in COLOURS.items() if near(d["color"], c)), None)
                pts = [d["items"][0][1]] + [it[2] for it in d["items"] if it[0] == "l"]
                curves[method] = {
                    "pt": [[round(p.x, 3), round(p.y, 3)] for p in pts],
                    "xy": [[round(ax[0] + ax[1] * p.x, 5), round(ay[0] + ay[1] * p.y, 5)] for p in pts],
                }
            out[f"{name}.{gammas[col]}"] = {
                "box_pt": [round(v, 3) for v in panel],
                "x_axis": {"ticks_pt": xt, "values": [float(v) for v in xv], "a": ax[0], "b": ax[1], "residual": ax[2]},
                "y_axis": {"ticks_pt": yt, "values": [float(v) for v in yv], "a": ay[0], "b": ay[1], "residual": ay[2]},
                "curves": curves,
            }
    return out


def render(doc, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    for name, (pn, clip) in PANELS.items():
        pix = doc[pn].get_pixmap(dpi=DPI, clip=pymupdf.Rect(*clip), alpha=False)
        pix.save(outdir / f"{name}.png")


def main(argv):
    pdf, out = argv[1], argv[2]
    doc = pymupdf.open(pdf)
    from networks import read_network  # the network drawings of Figures 2 and 3

    values = {
        "source": "vector drawings of the paper's PDF (Genome Biology 2004, 5:R92)",
        "dpi": DPI,
        "panels_pt": {k: {"page": v[0] + 1, "box": list(v[1])} for k, v in PANELS.items()},
        "fig1": read_fig1(doc[3]),
        "fig4": read_fig4(doc[6]),
        "fig6": read_fig6(doc[9]),
        "fig2": read_network(doc[4], "fig2"),
        "fig3a": read_network(doc[5], "fig3a"),
        "fig3b": read_network(doc[5], "fig3b"),
    }
    Path(out).write_text(json.dumps(values, indent=1))
    if "--render" in argv:
        render(doc, argv[argv.index("--render") + 1])
    f1, f4 = values["fig1"], values["fig4"]
    print("fig1: points", f1["a"]["n_points"], f1["c"]["n_points"],
          "bars", f1["b"]["counts"], sum(f1["b"]["counts"]))
    print("fig4: points", [f4[k]["n_points"] for k in "abc"])
    print("fig6:", {k: {m: len(c["xy"]) for m, c in v["curves"].items()} for k, v in values["fig6"].items()})
    for k in ("fig2", "fig3a", "fig3b"):
        print(k, "edges", len(values[k]["edges"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
