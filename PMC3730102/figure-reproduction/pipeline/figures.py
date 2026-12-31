"""Draw every attempted panel from our numbers on the published panel's own layout, and overlay the two.

figures.py PAPER_DIR OUT_DIR RUN_DIR OUTDIR

PAPER_DIR holds PMC's open-access PDF of the paper (PMC3730102.1.pdf). Its pages are rendered at 600 dpi with
pdftoppm and each published panel is cropped from them (published/fig*.png). Each of our panels
(fig*_ours.png) has the same pixel size and takes its positions from the published one:

- labels, axes, ticks and legend keys that the PDF holds as vector outlines are drawn from those outlines,
  so they are the paper's, at the paper's positions;
- everything that depends on data (bars, curves, heat-map cells, symbols, numbers, surface) is drawn from our
  numbers on the pixel grid measured on the published panel;
- labels that exist only inside a raster image (Fig. 6) are set in our font and fitted to the bounding box
  of the published label.

Rows, columns and dendrograms keep the paper's order; the dendrograms of Fig. 2E are the paper's and are
drawn grey. The overlay puts the published panel in the red channel and ours in green and blue
(fig*_overlay.png): cyan is ink only in the paper, red ink only in ours, black both. Because the static
elements are shared, the overlay shows where the data differ and says nothing independent about layout.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pdfplumber  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402
from matplotlib.patches import PathPatch, Polygon, Rectangle  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402
from matplotlib.textpath import TextPath  # noqa: E402
from matplotlib.transforms import Affine2D  # noqa: E402
from PIL import Image  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from settings import CONDITIONS, LOCATIONS  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
DPI = 600
S = DPI / 72  # pixels per PDF point
JET = plt.get_cmap("jet")
# Liberation Sans has Arial's metrics (the paper's figures are set in Arial); DejaVu Sans is the fallback.
FONT = "Liberation Sans" if any(f.name == "Liberation Sans" for f in font_manager.fontManager.ttflist) else "DejaVu Sans"

# Where each figure sits in the PDF: its page and the top-left corner of the figure in the 600 dpi page render.
# Found once by normalised cross-correlation of PMC's figure JPEG against the render (0.92 to 0.98).
FIGURES = {
    "fig2": {"page": 4, "x0": 539, "y0": 606},
    "fig3": {"page": 5, "x0": 539, "y0": 580},
    "fig4": {"page": 7, "x0": 813, "y0": 598},
    "fig5": {"page": 8, "x0": 1084, "y0": 599},
    "fig6": {"page": 9, "x0": 1068, "y0": 600},
}
# Published panels: figure and crop box (left, top, right, bottom) in 600 dpi pixels from the figure's corner.
PANELS = {
    "fig2a": ("fig2", (0, 0, 1340, 1300)), "fig2b": ("fig2", (1345, 0, 2650, 1300)),
    "fig2c": ("fig2", (0, 1285, 1340, 2550)), "fig2d": ("fig2", (1345, 1310, 2650, 2550)),
    "fig2e": ("fig2", (2645, 0, 4000, 2550)),
    "fig3a": ("fig3", (0, 0, 450, 1060)), "fig3e": ("fig3", (0, 1068, 450, 2336)),
    "fig3i": ("fig3", (0, 2387, 1935, 3517)),
    "fig4a": ("fig4", (0, 0, 690, 1300)),
    "fig5a": ("fig5", (0, 0, 2897, 1045)), "fig5b": ("fig5", (0, 950, 537, 2055)),
    "fig5c": ("fig5", (0, 2146, 537, 3117)),
    "fig6a": ("fig6", (0, 0, 406, 971)), "fig6b": ("fig6", (1131, 0, 1526, 971)),
    "fig6c": ("fig6", (0, 1024, 406, 2152)),
}
# Parts of a crop that belong to the neighbouring panel, blanked in the published crop and in ours
MASKS = {"fig2a": [(0, 1262, 200, 1300)], "fig2c": [(200, 0, 1340, 25)], "fig5a": [(0, 885, 420, 1045)],
         "fig5b": [(340, 0, 537, 55)]}
CLM_PANELS = {"fig3a": "NKX2-2", "fig3e": "CPB1", "fig4a": "KIF13A", "fig5b": "RNF138", "fig5c": "TLX3",
              "fig6a": "GFRA4", "fig6b": "PSPN", "fig6c": "RET"}


def page_box(key):
    name, (l, t, r, b) = PANELS[key]
    f = FIGURES[name]
    return f["page"], (f["x0"] + l, f["y0"] + t, f["x0"] + r, f["y0"] + b)


def published_panels(pdf: Path, dest: Path) -> dict[str, tuple[int, int]]:
    """Render the figure pages at 600 dpi and crop every published panel; returns each panel's pixel size."""
    sizes = {}
    with tempfile.TemporaryDirectory() as tmp:
        for page in sorted({f["page"] for f in FIGURES.values()}):
            subprocess.run(["pdftoppm", "-r", str(DPI), "-f", str(page), "-l", str(page), "-png",
                            "-singlefile", str(pdf), f"{tmp}/p{page}"], check=True)
        for key in PANELS:
            page, box = page_box(key)
            im = Image.open(f"{tmp}/p{page}.png").convert("RGB").crop(box)
            for mask in MASKS.get(key, []):
                im.paste("white", mask)
            im.save(dest / f"{key}.png", optimize=True)
            sizes[key] = im.size
    return sizes


SIZES: dict[str, tuple[int, int]] = {}


# ---------------------------------------------------------------- vector outlines of the PDF
def _area(p):
    x, y = p[:, 0], p[:, 1]
    return float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def even_odd(subpaths):
    """Agg fills by the non-zero rule only: turn each sub-path by its nesting depth so that holes stay open."""
    polys = [np.array([pt for _, pts in sp for pt in pts], float) for sp in subpaths]
    verts, codes = [], []
    for i, (sp, poly) in enumerate(zip(subpaths, polys)):
        depth = sum(1 for j, q in enumerate(polys)
                    if j != i and len(q) > 2 and MPath(q).contains_point(poly[0]))
        segs = list(sp)
        if len(poly) > 2 and (_area(poly) > 0) == bool(depth % 2):  # reverse this sub-path
            flat = [(op, pts) for op, pts in segs]
            start = flat[0][1][0]
            prev_end = [start] + [pts[-1] for _, pts in flat[1:]]
            segs = [("m", [prev_end[-1]])]
            for k in range(len(flat) - 1, 0, -1):
                op, pts = flat[k]
                segs.append((op, list(pts[:-1][::-1]) + [prev_end[k - 1]]))
        for op, pts in segs:
            verts += pts
            codes += {"m": [MPath.MOVETO], "l": [MPath.LINETO], "c": [MPath.CURVE4] * 3}[op]
        verts.append(segs[0][1][0])
        codes.append(MPath.CLOSEPOLY)
    return MPath(verts, codes)


def contains(a, b):
    return b[0] >= a[0] - 0.2 and b[1] >= a[1] - 0.2 and b[2] <= a[2] + 0.2 and b[3] <= a[3] + 0.2


# The PDF's curve colours, as pdftoppm renders them
RED, GREEN, BLUE = (1.0, 0.0, 0.0), (0.0, 0.69, 0.31), (0.0, 0.0, 1.0)


def as_rendered(col):
    for pdf_colour, shown in (((0.855, 0, 0), RED), ((0.384, 0.682, 0.345), GREEN), ((0, 0.008, 0.976), BLUE)):
        if max(abs(a - b) for a, b in zip(col, pdf_colour)) < 0.01:
            return shown
    return col


def outlines(pdf: Path) -> dict[str, list]:
    """Filled vector paths of each panel, in drawing order, in the panel's pixel coordinates."""
    out = {}
    with pdfplumber.open(pdf) as doc:
        layouts = {f["page"]: (doc.pages[f["page"] - 1].height, list(doc.pages[f["page"] - 1].layout))
                   for f in FIGURES.values()}
    for key in PANELS:
        page, (l, t, r, b) = page_box(key)
        height, objs = layouts[page]
        items = []
        for o in objs:
            path = getattr(o, "original_path", None)
            if not path or not o.fill:
                continue
            x0, x1, y0, y1 = o.x0 * S - l, o.x1 * S - l, (height - o.y1) * S - t, (height - o.y0) * S - t
            if x1 <= 0 or y1 <= 0 or x0 >= r - l or y0 >= b - t or (x1 - x0) > 1.5 * (r - l):
                continue
            subs = []
            for seg in path:
                if seg[0] == "h":
                    continue
                pts = [(x * S - l, (height - y) * S - t) for x, y in seg[1:]]
                if seg[0] == "m":
                    subs.append([])
                subs[-1].append((seg[0], pts))
            subs = [s for s in subs if len(s) > 1]
            if not subs:
                continue
            col = o.non_stroking_color
            col = tuple(col) if isinstance(col, (list, tuple)) else (col or 0,)
            col = as_rendered(col * 3 if len(col) == 1 else col[:3])
            # pdfminer splits a PDF path into one object per sub-path, in either order: put a letter's holes
            # back with its outline so that they stay open
            box = (x0, y0, x1, y1)
            last = items[-1] if items else None
            if last and last["color"] == col and contains(last["box"], box):
                last["subs"] += subs
                continue
            while items and items[-1]["color"] == col and contains(box, items[-1]["box"]):
                subs = items.pop()["subs"] + subs
            items.append({"box": box, "color": col, "subs": subs})
        out[key] = items
    return out


OUTLINES: dict[str, list] = {}


class Panel:
    """A canvas in the published panel's pixel coordinates (origin top left)."""

    def __init__(self, key, pub_dir=None):
        self.key = key
        self.w, self.h = SIZES[key]
        self.fig = plt.figure(figsize=(self.w / DPI, self.h / DPI), dpi=DPI)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, self.w)
        self.ax.set_ylim(self.h, 0)
        self.ax.axis("off")
        self.z = 1
        self.pub = None if pub_dir is None else np.asarray(Image.open(pub_dir / f"{key}.png").convert("L"))

    def add(self, patch):
        self.z += 1
        patch.set_zorder(self.z)
        self.ax.add_patch(patch)

    def static(self, is_data=lambda box, color: False, recolor=lambda box, color: None):
        """Draw the paper's outlines, leaving out those that stand for data; return the boxes left out."""
        left = []
        for o in OUTLINES[self.key]:
            if is_data(o["box"], o["color"]):
                left.append(o["box"])
                continue
            color = recolor(o["box"], o["color"]) or o["color"]
            self.add(PathPatch(even_odd(o["subs"]), fc=color, ec="none", lw=0))
        return left

    def rect(self, x0, y0, x1, y1, color):
        self.add(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=color, ec="none", lw=0))

    def frame(self, x0, y0, x1, y1, width, color):
        """A square outline drawn inside the given box."""
        for box in ((x0, y0, x1, y0 + width), (x0, y1 - width, x1, y1),
                    (x0, y0, x0 + width, y1), (x1 - width, y0, x1, y1)):
            self.rect(*box, color)

    def line(self, x, y, color="black", width=3.0, ls="-"):
        """A polyline; width and dash lengths are in pixels."""
        self.z += 1
        k = 72 / DPI
        style = ls if isinstance(ls, str) else (0, tuple(v / width for v in ls[1]))
        self.ax.plot(x, y, color=color, lw=width * k, ls=style, zorder=self.z, solid_capstyle="butt")

    def text(self, x, y, s, cap, ha="left", color="black", bold=True, italic=False, angle=0.0, halo=False):
        """Text with capitals `cap` pixels high, baseline at y (before turning by `angle` about (x, y))."""
        prop = FontProperties(family=FONT, weight="bold" if bold else "normal",
                              style="italic" if italic else "normal")
        ref = TextPath((0, 0), "H", size=100, prop=prop).get_extents().height
        tp = TextPath((0, 0), s, size=100 * cap / ref, prop=prop)
        ext = tp.get_extents()
        dx = {"left": -ext.x0, "center": -(ext.x0 + ext.x1) / 2, "right": -ext.x1}[ha]
        tr = Affine2D().translate(dx, 0).scale(1, -1).rotate_deg(-angle).translate(x, y)
        path = tr.transform_path(tp)
        if halo:  # a white edge keeps a label readable where it crosses the surface
            self.add(PathPatch(path, fc="white", ec="white", lw=8 * 72 / DPI, joinstyle="round"))
        self.add(PathPatch(path, fc=color, ec="none", lw=0))

    def fit(self, search, s, italic=False, vertical=False, color="black"):
        """Set `s` in the bounding box of the published label found inside `search`."""
        x0, y0, x1, y1 = search
        ys, xs = np.nonzero(self.pub[y0:y1, x0:x1] < 120)
        if not len(xs):
            return
        bx0, bx1, by0, by1 = x0 + xs.min(), x0 + xs.max() + 1, y0 + ys.min(), y0 + ys.max() + 1
        prop = FontProperties(family=FONT, weight="bold", style="italic" if italic else "normal")
        tp = TextPath((0, 0), s, size=100, prop=prop)
        tr = Affine2D().scale(1, -1)
        if vertical:
            tr = tr.rotate_deg(-90)
        path = tr.transform_path(tp)
        ext = path.get_extents()
        place = (Affine2D().translate(-ext.x0, -ext.y0).scale((bx1 - bx0) / ext.width, (by1 - by0) / ext.height)
                 .translate(bx0, by0))
        self.add(PathPatch(place.transform_path(path), fc=color, ec="none", lw=0))

    def colorbar(self, x0, y0, x1, y1, vertical=True):
        n = 64
        for i in range(n):
            if vertical:
                self.rect(x0, y1 - (i + 1.3) * (y1 - y0) / n if i < n - 1 else y0, x1, y1 - i * (y1 - y0) / n,
                          JET(i / (n - 1)))
            else:
                self.rect(x0 + i * (x1 - x0) / n, y0, min(x1, x0 + (i + 1.3) * (x1 - x0) / n), y1, JET(i / (n - 1)))

    def save(self, out):
        for x0, y0, x1, y1 in MASKS.get(self.key, []):
            self.rect(x0, y0, x1, y1, "white")
        self.fig.savefig(out / f"{self.key}_ours.png", dpi=DPI, metadata={"Software": None})
        plt.close(self.fig)
        im = Image.open(out / f"{self.key}_ours.png")
        if im.size != (self.w, self.h):  # rounding of the figure size: pad or crop to the published pixel size
            canvas = Image.new("RGBA", (self.w, self.h), "white")
            canvas.paste(im, (0, 0))
            canvas.save(out / f"{self.key}_ours.png", optimize=True)


def overlay(key, pub_dir, out):
    pub = Image.open(pub_dir / f"{key}.png").convert("L")
    ours = Image.open(out / f"{key}_ours.png").convert("L")
    rgb = np.stack([np.asarray(pub), np.asarray(ours), np.asarray(ours)], axis=2)
    Image.fromarray(rgb.astype(np.uint8)).save(out / f"{key}_overlay.png", optimize=True)


def centre(box):
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def inside(box, x0, y0, x1, y1):
    cx, cy = centre(box)
    return x0 <= cx <= x1 and y0 <= cy <= y1


def is_black(color):
    return max(color) < 0.05


def is_white(color):
    return min(color) > 0.95


def union(boxes):
    a = np.array(boxes)
    return a[:, 0].min(), a[:, 1].min(), a[:, 2].max(), a[:, 3].max()


# ---------------------------------------------------------------- Fig. 2
def fig2a(d, out):
    p = Panel("fig2a")
    base, unit = 1135.8, 1188.75  # pixel row of 0.0 and pixels per 1.0 on the y axis
    bars = [(216.1, 311.1), (336.9, 432.2), (457.9, 553.2), (700.0, 795.0), (820.7, 916.0), (941.7, 1037.1),
            (1183.8, 1278.8)]

    def data(b, c):
        w, h = b[2] - b[0], b[3] - b[1]
        bar = 90 < w < 100 and h > 100
        dashes = 786 < b[1] < 796 and b[3] < 797 and w < 12 and b[0] > 205
        errorbar = b[0] > 1180 and b[2] < 1285 and 760 < b[1] and b[3] < 800
        bracket = (inside(b, 780, 180, 1085, 195) or inside(b, 1030, 300, 1085, 315)
                   or inside(b, 1050, 195, 1090, 300))
        label = b[0] > 1085 and b[3] < 345
        return bar or dashes or errorbar or bracket or label

    p.static(data)
    a, q = d["all_pairs"], d["ppi"]
    vals = [a["positive"], a["none"], a["negative"], q["positive"], q["none"], q["negative"], d["random"]]
    y = lambda v: base - v * unit
    p.line([205, 1292], [y(d["random"])] * 2, width=2.5, ls=(0, (8, 2.4)))
    for (x0, x1), v in zip(bars, vals):
        p.rect(x0, y(v), x1, base, "black")
    mid = sum(bars[6]) / 2
    p.line([mid, mid], [y(d["random"]), y(d["random"] + d["random_sd"])], width=2.5)
    p.line([mid - 16, mid + 16], [y(d["random"] + d["random_sd"])] * 2, width=2.5)
    top, low = y(q["positive"]), y(q["negative"])
    p.line([795, 1081], [top, top], width=2.8)
    p.line([1037, 1081], [low, low], width=2.8)
    p.line([1071, 1071], [top, low], width=2.5)
    head = min(22.0, (low - top) / 3)
    for tip, sign in ((top, 1), (low, -1)):
        p.add(Polygon([(1071, tip), (1060, tip + sign * head), (1082, tip + sign * head)], fc="black", ec="none"))
    pv = d["ppi_pos_minus_neg_p"]
    mid_y = (top + low) / 2
    p.text(1093, mid_y - 3, f"{q['positive'] - q['negative']:.2f}", 33)
    p.text(1093, mid_y + 52, "(p < 0.001)" if pv < 0.001 else f"(p = {pv:.3f})", 33)
    p.save(out)


def fig2b(d, out):
    p = Panel("fig2b")
    l, t = PANELS["fig2b"][1][:2]
    fx = lambda x: x - l
    fy = lambda y: y - t
    legend_keys = (fx(1885), fy(850), fx(2045), fy(1100))
    values = (fx(2062), fy(848), fx(2220), fy(1100))
    plot = (fx(1541), fy(55), fx(2603), fy(1131))
    texts = [(fx(2215), fy(245), fx(2600), fy(455)), (fx(2100), fy(440), fx(2500), fy(845)),
             (fx(2045), fy(845), fx(2480), fy(1110)), legend_keys]

    def data(b, c):
        if inside(b, *values) and (b[2] - b[0]) < 40 and b[0] < fx(2190):  # the four AUC numbers
            return True
        if inside(b, *legend_keys):
            return False
        curve = not is_black(c) and not is_white(c)
        black_curve = (is_black(c) and b[0] >= plot[0] - 6 and b[1] >= plot[1] - 6 and b[3] < plot[3] + 2
                       and b[2] <= plot[2] + 6 and not any(inside(b, *r) for r in texts)
                       and (b[2] - b[0]) > 3 and (b[3] - b[1]) > 3)
        return curve or black_curve

    left = p.static(data)
    x0, x1 = fx(1540.6), fx(2599.6)
    y0, y1 = fy(1133.2), fy(63.7)
    styles = [("single+physical+correlated", RED, "-"),
              ("physical+correlated", GREEN, (0, (34, 14, 6, 14))),
              ("physical", BLUE, (0, (13, 8))),
              ("correlated", "black", (0, (52, 24)))]
    for key, c, ls in styles:
        p.line(x0 + np.array(d[key]["roc_fpr"]) * (x1 - x0), y0 + np.array(d[key]["roc_tpr"]) * (y1 - y0),
               color=c, ls=ls, width=5.5)
    for i, (key, _, _) in enumerate(styles):
        p.text(fx(2092), fy(894 + i * 63.7), f"{d[key]['mean_auc']:.2f}", 32)
    p.save(out)


def fig2c(d, out):
    p = Panel("fig2c")
    t = PANELS["fig2c"][1][1]
    ticks = [b["box"] for b in OUTLINES["fig2c"] if is_black(b["color"])]
    yaxis = min((b for b in ticks if b[3] - b[1] > 700 and b[2] - b[0] < 6), key=lambda b: b[0])
    xaxis = min((b for b in ticks if b[2] - b[0] > 700 and b[3] - b[1] < 6), key=lambda b: -b[1])
    ax0, ay0, ay1 = (yaxis[0] + yaxis[2]) / 2, (xaxis[1] + xaxis[3]) / 2, yaxis[1] + 1.3
    xt = sorted((b[0] + b[2]) / 2 for b in ticks if b[2] - b[0] < 5 and 8 < b[3] - b[1] < 20 and b[1] > ay0 - 3)
    step = float(np.median(np.diff(xt)))  # pixels per decade
    X = lambda v: ax0 + (np.log10(v) - 2) * step
    Y = lambda v: ay0 + np.log10(np.asarray(v) / 1e-6) / 6 * (ay1 - ay0)
    legend = (290, 1945 - t, 940, 2250 - t)

    def data(b, c):
        if inside(b, *legend):
            return False
        curve = not is_black(c) and not is_white(c)
        black = (is_black(c) and b[0] > ax0 - 8 and b[3] < ay0 - 3 and b[1] > ay1 + 30
                 and (b[2] - b[0]) < 1.01 * (xaxis[2] - xaxis[0]) and b[1] != yaxis[1])
        return curve or black

    p.static(data)
    right = xaxis[2]
    p.line([ax0, right], [float(Y(d["random"]))] * 2, width=3.5, ls=(0, (20, 18)))
    for k, c in (("common", "black"), ("normal", GREEN), ("low", BLUE), ("high", RED)):
        v = np.array(d[k], float)
        x = X(np.array(d["x"], float))
        keep = x <= right + 1
        p.line(x[keep], np.where(v[keep] > 0, Y(np.where(v[keep] > 0, v[keep], 1.0)), np.nan), color=c, width=5.5)
    p.save(out)


def fig2d(d, out):
    p = Panel("fig2d")
    l, t = PANELS["fig2d"][1][:2]
    bars = sorted((o["box"] for o in OUTLINES["fig2d"]
                   if is_black(o["color"]) and 90 < o["box"][2] - o["box"][0] < 130 and o["box"][3] - o["box"][1] > 100),
                  key=lambda b: b[0])
    base, x_axis = max(b[3] for b in bars), 1545 - l

    def data(b, c):
        bar = b in bars
        label = b[0] > x_axis and b[3] < base - 40 and (b[2] - b[0]) < 40 and (b[3] - b[1]) < 45
        return bar or label

    p.static(data)
    unit = (2372.0 - 1397.0)  # pixels per 1.0
    for b, k in zip(bars, ["S", "N1", "N2", "L1", "L2", "TR"]):
        top = base - d[k] * unit
        p.rect(b[0], top, b[2], base, "black")
        p.text((b[0] + b[2]) / 2, top - 38, f"{d[k]:.2f}", 36, ha="center", bold=False)
    p.save(out)


# Fig. 2E in the paper's order of rows (feature sets) and columns (locations)
E_ROWS = ["GO", "dAA", "gAA", "cSCM", "cHPo", "cHPi", "pAA", "Motif",
          "N1_dAA", "N1_gAA", "N1_Motif", "N1_GO", "N1_cSCM", "N1_cHPo", "N1_cHPi", "N1_pAA",
          "N2_cSCM", "N2_cHPi", "N2_cHPo", "N2_pAA", "N1_AA", "N2_AA", "N2_dAA", "N2_gAA", "N2_Motif", "N2_GO",
          "L1", "AA", "L2"]
E_COLS = ["AT", "CY", "MT", "PX", "NU", "PM", "CC", "CT", "GL", "ER", "NO", "LS", "VU"]


def fig2e(d, out):
    p = Panel("fig2e")
    sets, locs = d["sets"], d["locations"]
    m = np.array([[d["single_auc"][s][j] for j in range(len(locs))] for s in sets])
    kinds = {"S": [s for s in sets if not s.startswith(("N1_", "N2_")) and s not in ("L1", "L2")],
             "N": [s for s in sets if s.startswith(("N1_", "N2_"))], "L": ["L1", "L2"]}
    avg = [m[[sets.index(s) for s in kinds[k]]].mean(axis=0) for k in ("S", "N", "L")] + [m.mean(axis=0)]
    final = np.array([d["location_auc"][loc] for loc in locs])
    order = [locs.index(c) for c in E_COLS]
    body = m[[sets.index(s) for s in E_ROWS]][:, order]
    extra = np.array(avg)[:, order]
    grid = np.vstack([body, extra, final[order]])
    grid = np.hstack([grid, np.r_[body.mean(axis=1), extra.mean(axis=1), final.mean()][:, None]])
    nr, nc = grid.shape
    gx, gy = np.linspace(10, 969, nc + 1), np.linspace(61, 2384, nr + 1)
    for i in range(nr):
        for j in range(nc):
            p.rect(gx[j], gy[i], gx[j + 1] + 0.6, gy[i + 1] + 0.6, JET(np.clip((grid[i, j] - 0.5) / 0.5, 0, 1)))
    for j, loc in enumerate(E_COLS):
        for s in d["selected"][loc]:
            i = E_ROWS.index(s)
            p.frame(gx[j], gy[i], gx[j + 1], gy[i + 1], 11, "white" if s == d["first"][loc] else "black")
    for i in range(nr):
        yc = (gy[i] + gy[i + 1]) / 2
        for x in (10, 943):
            p.rect(x, yc - 1.5, x + 26, yc + 1.5, "black")
    for j in range(nc):
        xc = (gx[j] + gx[j + 1]) / 2
        for y in (61, 2360):
            p.rect(xc - 1.5, y, xc + 1.5, y + 24, "black")
    # the dendrograms are the paper's clustering, which fixes the order: grey, so they do not read as ours
    dendrogram = lambda b, c: ((0.6, 0.6, 0.6) if (b[0] >= 965 and b[2] <= 1112 and b[1] > 61 and b[3] < 2040)
                               or (b[1] >= 2380 and b[3] <= 2442 and b[2] < 900) else None)
    p.static(lambda b, c: is_white(c), recolor=dendrogram)
    p.colorbar(996, 2387, 1074, 2523)
    p.save(out)


# ---------------------------------------------------------------- location maps
def edges(first, last, inner):
    return [first, *inner, last]


# Pixel edges of the 4 columns and 13 rows of each published map, measured on the published panel
GRID = {
    "fig3a": ([117, 193, 273, 354, 435], np.linspace(17, 1059, 14)),
    "fig3e": ([117, 192, 273, 354, 435], np.linspace(2, 1044, 14)),
    "fig4a": ([200, 275, 355, 434, 515], np.linspace(104, 1137, 14)),
    "fig5b": ([117, 188, 260, 331, 403], np.linspace(176, 1102, 14)),
    "fig5c": ([120, 191, 262, 334, 405], np.linspace(38, 962, 14)),
    "fig6a": ([128, 194, 263, 331, 399], np.linspace(70, 962, 14)),
    "fig6b": ([116, 183, 252, 320, 388], np.linspace(71, 964, 14)),
    "fig6c": ([119, 186, 255, 323, 392], np.linspace(66, 959, 14)),
}
CBAR = {"fig3e": (38, 1069, 95, 1212), "fig4a": (526, 993, 582, 1136), "fig5b": (416, 177, 476, 306),
        "fig6c": (66, 970, 116, 1092)}
# Fig. 6 writes vacuole as VU, the other figures as VO
FIG6_ROWS = [x for x in LOCATIONS]


def clm(P, known, key, out, pub_dir):
    """Conditional location map: GO and the three conditions (columns) by 13 locations (rows), white grid,
    H on the location with the highest possibility of each condition."""
    m = np.column_stack([known.astype(float), P])  # 13 x 4
    p = Panel(key, pub_dir)
    gx, gy = GRID[key]
    for i in range(13):
        for j in range(4):
            p.rect(gx[j], gy[i], gx[j + 1], gy[i + 1], JET(float(np.clip(m[i, j], 0, 1))))
    for x in gx[1:-1]:
        p.rect(x - 1.5, gy[0], x + 1.5, gy[-1], (0.8, 0.8, 0.92))
    for y in gy[1:-1]:
        p.rect(gx[0], y - 1.5, gx[-1], y + 1.5, (0.8, 0.8, 0.92))
    for i in range(13):
        yc = (gy[i] + gy[i + 1]) / 2
        for x in (gx[0], gx[-1] - 20):
            p.rect(x, yc - 1.5, x + 20, yc + 1.5, "black")
    for j in range(4):
        xc = (gx[j] + gx[j + 1]) / 2
        for y in (gy[0], gy[-1] - 20):
            p.rect(xc - 1.5, y, xc + 1.5, y + 20, "black")
    for c in range(1, 4):
        r = int(np.argmax(m[:, c]))
        x, y = gx[c] + 3, gy[r + 1] - 3
        p.rect(x, y - 30, x + 25, y, "white")
        p.text(x + 12.5, y - 6, "H", 19, ha="center")
    if key in CBAR:
        p.colorbar(*CBAR[key])
    p.static()
    if key.startswith("fig6"):
        # Fig. 6 is one raster image: its labels are set here, fitted to the published label boxes
        letter, title = {"fig6a": ("A", "GFRA4"), "fig6b": ("B", "PSPN"), "fig6c": ("C", "RET")}[key]
        p.fit((0, 0, gx[0] - 70, int(gy[0]) - 4), letter)
        p.fit((gx[0], 0, gx[-1], int(gy[0]) - 4), title)
        for i, loc in enumerate(FIG6_ROWS):
            p.fit((gx[0] - 75, int(gy[i]) + 8, gx[0] - 6, int(gy[i + 1]) - 8), loc)
        if key == "fig6c":
            for j, label in enumerate(["GO", "Normal", "Low", "High"]):
                p.fit((gx[j] + 8, int(gy[-1]) + 5, gx[j + 1] - 8, p.h), label, vertical=True)
            p.fit((20, 965, 62, 1010), "1")
            p.fit((20, 1055, 62, 1105), "0")
    p.save(out)


def fig3i(cells, out):
    prots = []
    for c in cells:
        if c["protein"] not in prots:
            prots.append(c["protein"])
    assert prots[:3] == ["AGAP1", "CPB1", "FOXO1"], "Fig. 3I column labels are the paper's, in its order"
    locs = ["CY", "ER", "GL", "NU", "PM"]
    p = Panel("fig3i")
    gx, gy = np.linspace(109, 1928, len(prots) + 1), np.linspace(364, 818, 6)
    by = {(locs.index(c["location"]), prots.index(c["protein"])): c for c in cells}
    for i in range(5):
        for j in range(len(prots)):
            c = by.get((i, j))
            color = "white" if c is None or c["P"] is None else JET(c["P"])
            p.rect(gx[j], gy[i], gx[j + 1] + 0.6, gy[i + 1] + 0.6, color)
    for x in gx:
        p.rect(x - 1.2, gy[0], x + 1.2, gy[-1], "black")
    for y in gy:
        p.rect(gx[0], y - 1.2, gx[-1], y + 1.2, "black")
    for (i, j), c in by.items():
        if c["predicted"]:
            p.frame(gx[j] + 1, gy[i] + 1, gx[j + 1] - 1, gy[i + 1] - 1, 11, "black")
        xc, yc = (gx[j] + gx[j + 1]) / 2, (gy[i] + gy[i + 1]) / 2
        color = "black" if c["predicted"] == c["actual"] else "white"
        if c["actual"]:
            p.rect(xc - 16, yc - 4.5, xc + 16, yc + 4.5, color)
            p.rect(xc - 4.5, yc - 16, xc + 4.5, yc + 16, color)
        else:
            p.rect(xc - 18, yc - 4, xc + 18, yc + 4, color)
    p.static(lambda b, c: inside(b, gx[0], gy[0], gx[-1], gy[-1]))
    p.colorbar(112, 866, 398, 925, vertical=False)
    p.save(out)


# ---------------------------------------------------------------- Fig. 5A
def homography(src, dst):
    rows, rhs = [], []
    for (u, v), (x, y) in zip(src, dst):
        rows += [[u, v, 1, 0, 0, 0, -u * x, -v * x], [0, 0, 0, u, v, 1, -u * y, -v * y]]
        rhs += [x, y]
    h = np.r_[np.linalg.solve(np.array(rows, float), np.array(rhs, float)), 1].reshape(3, 3)

    def project(u, v):
        x, y, w = h @ [u, v, 1]
        return np.array([x / w, y / w])

    return project


def fig5a(d, out):
    """The landscape of mislocations: share of each kind (normal-brain location to glioma location) as a surface,
    with strips for the total share leaving (normal brain) and entering (glioma) each location."""
    n = len(LOCATIONS)
    m = np.zeros((n, n))  # [from, to]
    tot = max(sum(d["by_kind"].values()), 1)
    for k, v in d["by_kind"].items():
        f, t = k.split(">")
        m[LOCATIONS.index(f), LOCATIONS.index(t)] = 100.0 * v / tot
    p = Panel("fig5a")
    # the floor's four corners (normal brain index, glioma index) as measured on the published panel
    floor = homography([(0, 0), (12, 0), (0, 12), (12, 12)], [(1392, 909), (487, 692), (2363, 706), (1439, 487)])
    unit = (692 - 207) / 20.0  # pixels per 1 % on the z axis
    at = lambda u, v, z: floor(u, v) - np.array([0, z * unit])
    grey = (0.86, 0.86, 0.86)
    for i in range(n):
        for a, b in ((floor(12, i), at(12, i, 21.5)), (floor(i, 12), at(i, 12, 21.5))):
            p.line([a[0], b[0]], [a[1], b[1]], color=grey, width=3, ls=(0, (6, 10)))
    for z in (5, 10, 15, 20):
        a, b, c = at(12, 0, z), at(12, 12, z), at(0, 12, z)
        p.line([a[0], b[0], c[0]], [a[1], b[1], c[1]], color=grey, width=3, ls=(0, (6, 10)))
    sub = 8
    for s in range(22, -1, -1):  # cells from the back to the front
        for i in range(12):
            j = s - i
            if not 0 <= j < 12:
                continue
            z00, z10, z01, z11 = m[i, j], m[i + 1, j], m[i, j + 1], m[i + 1, j + 1]
            z = lambda a, b: z00 * (1 - a) * (1 - b) + z10 * a * (1 - b) + z01 * (1 - a) * b + z11 * a * b
            for a in range(sub - 1, -1, -1):
                for b in range(sub - 1, -1, -1):
                    q = [(a, b), (a + 1, b), (a + 1, b + 1), (a, b + 1)]
                    pts = [at(i + x / sub, j + y / sub, z(x / sub, y / sub)) for x, y in q]
                    color = JET(float(np.clip(z((a + 0.5) / sub, (b + 0.5) / sub) / 40, 0, 1)))
                    p.add(Polygon(pts, fc=color, ec=color, lw=0.08))
    # margin strips: total share leaving (normal brain) and entering (glioma) each location
    for share, ends in ((m.sum(axis=1), ((342, 790), (353, 739), (1338, 985), (1322, 1038))),
                        (m.sum(axis=0), ((1440, 1031), (1431, 978), (2481, 758), (2496, 823)))):
        o0, i0, i1, o1 = (np.array(v, float) for v in ends)
        # normal brain reads VO..AT from left to right, glioma AT..VO
        values = share[::-1] if ends[0][0] < 1000 else share
        for k in range(n):
            a, b = k / n, (k + 1) / n
            p.add(Polygon([i0 + (i1 - i0) * a, i0 + (i1 - i0) * b, o0 + (o1 - o0) * b, o0 + (o1 - o0) * a],
                          fc=JET(float(np.clip(values[k] / 40, 0, 1))), ec="none"))
    # the paper's own peak labels are data: everything in the plot area above the axis names
    p.static(lambda b, c: b[0] > 600 and b[2] < 2430 and b[3] < 640)
    taken: list[tuple[float, float]] = []
    for k, v in sorted(d["by_kind"].items(), key=lambda t: -t[1])[:7]:
        f, t = k.split(">")
        i, j = LOCATIONS.index(f), LOCATIONS.index(t)
        x, y = at(i, j, m[i, j])
        y -= 30
        while any(abs(x - a) < 390 and abs(y - b) < 52 for a, b in taken):
            y -= 52
        taken.append((x, y))
        p.text(x, y, f"{f} \u2192 {t} ({m[i, j]:.2f})", 30, ha="center", angle=13, halo=True)
    p.colorbar(2476, 429, 2533, 616)
    p.save(out)


def main(paper: Path, outdir: Path, run: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    pub_dir = dest / "published"
    pub_dir.mkdir(exist_ok=True)
    SIZES.update(published_panels(paper / "PMC3730102.1.pdf", pub_dir))
    OUTLINES.update(outlines(paper / "PMC3730102.1.pdf"))
    f2 = json.load(open(outdir / "fig2.json"))
    cl = json.load(open(outdir / "clm.json"))
    z = np.load(run / "clm.npz")
    symbols, known = {}, {}
    for line in list(open(run / "proteins.tsv"))[1:]:
        a, s, locs = line.split("\t")[:3]
        symbols.setdefault(s.upper(), a)
        known[a] = {x for x in locs.split(",") if x}
    pos = {a: i for i, a in enumerate(z["accessions"])}
    fig2a(f2["fig2a"], dest)
    fig2b(f2["fig2b"], dest)
    fig2c(f2["fig2c"], dest)
    fig2d(f2["fig2d"], dest)
    fig2e(f2["fig2e"], dest)
    for key, sym in CLM_PANELS.items():
        acc = symbols[sym]
        k = np.array([loc in known[acc] for loc in LOCATIONS])
        clm(z["P"][pos[acc]], k, key, dest, pub_dir)
    fig3i(cl["fig3i"]["cells"], dest)
    fig5a(cl["mislocations"], dest)
    for key in sorted(PANELS):
        overlay(key, pub_dir, dest)
    json.dump({"panels": sorted(PANELS), "dpi": DPI, "font": FONT, "figures": FIGURES,
               "boxes": {k: v[1] for k, v in PANELS.items()}, "sizes": SIZES},
              open(dest / "figures.json", "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
