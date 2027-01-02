"""Figs S1, S6 and S7: read the published values off the pictures, draw ours on the published frames.

usage: figures.py PUBLISHED_DIR CROSSVAL.json NONREDUNDANT.json OUT_DIR

PUBLISHED_DIR holds figS1.png, figS6.png and figS7.png, the 2400 x 1800 pictures embedded in the paper's
Supplementary Information PDF (pages 16, 21 and 22, taken out unchanged with pdfimages).

For each figure:
  figSN_ours.png     the published picture with its data marks removed and ours drawn in their place, in the
                     published colours; axes, tick labels and legend are the published ones
  figSN_overlay.png  red channel the published picture, green and blue ours: cyan is ink only in the paper,
                     red ink only in ours, black both
and figures.json: the pixel-to-data map of each axes (fitted to the tick marks, with its residual), the
values read from the published picture, and ours next to them.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from common import KEYS, MEASURES

pub_dir, cv_f, nr_f, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
out.mkdir(parents=True, exist_ok=True)
cv = json.load(open(cv_f))
nr = json.load(open(nr_f))
DPI = 400  # the pictures are embedded at 400 pixels per inch (pdfimages -list)

# Tick marks: (pixel position of the middle of the mark, printed label), measured on the pictures.
AXES = {
    "figS1": {"x": [(310.5, 0.45), (543.5, 0.5), (776.5, 0.55), (1008.5, 0.6), (1241.5, 0.65)],
              "y": [(134.5, 1.0), (427.5, 0.95), (720.5, 0.9), (1014.5, 0.85), (1307.5, 0.8), (1601.5, 0.75)],
              "box": (311, 2172, 134, 1602), "legend": (1376, 2180, 1179, 1600)},
    "figS6.CRD": {"x": [(311.5, 0.0), (2171.5, 10.0)],
                  "y": [(167.5, 1.0), (360.5, 0.8), (554.5, 0.6), (748.5, 0.4)], "box": (311, 2172, 167, 749)},
    "figS6.NCRD": {"x": [(311.5, 0.0), (2171.5, 10.0)],
                   "y": [(1020.5, 1.0), (1213.5, 0.8), (1407.5, 0.6), (1601.5, 0.4)], "box": (311, 2172, 1020, 1602)},
    "figS7": {"x": [(311.5, 0.0), (683.5, 0.2), (1055.5, 0.4), (1427.5, 0.6), (1799.5, 0.8), (2171.5, 1.0)],
              "y": [(134.5, 1.0), (280.5, 0.9), (427.5, 0.8), (574.5, 0.7), (720.5, 0.6), (867.5, 0.5), (1014.5, 0.4)],
              "box": (311, 2172, 134, 1602), "legend": (1086, 2158, 1217, 1589)},
}


def fit(ticks):
    """Least-squares line value = a + b * pixel through the tick marks; the residual in data units."""
    p, v = np.array(ticks, dtype=float).T
    b, a = np.polyfit(p, v, 1)
    return a, b, float(np.abs(a + b * p - v).max())


class Frame:
    def __init__(self, name):
        spec = AXES[name]
        self.ax, self.bx, self.rx = fit(spec["x"])
        self.ay, self.by, self.ry = fit(spec["y"])
        self.box = spec["box"]
        self.legend = spec.get("legend")

    def px(self, x):
        return (np.asarray(x, dtype=float) - self.ax) / self.bx

    def py(self, y):
        return (np.asarray(y, dtype=float) - self.ay) / self.by

    def x(self, px):
        return self.ax + self.bx * np.asarray(px, dtype=float)

    def y(self, py):
        return self.ay + self.by * np.asarray(py, dtype=float)

    def limits(self):
        x0, x1, y0, y1 = self.box
        return [float(self.x(x0 + 0.5)), float(self.x(x1 - 0.5))], [float(self.y(y1 - 0.5)), float(self.y(y0 + 0.5))]

    def record(self):
        xl, yl = self.limits()
        return {"x_limits": [round(v, 4) for v in xl], "y_limits": [round(v, 4) for v in yl],
                "x_tick_residual": round(self.rx, 5), "y_tick_residual": round(self.ry, 5)}


def colour_mask(img, name):
    r, g, b = (img[..., i].astype(int) for i in range(3))
    if name == "black":
        return (r < 90) & (g < 90) & (b < 90)
    if name == "blue":
        return (b > 150) & (r < 110) & (g < 130)
    if name == "red":
        return (r > 150) & (g < 130) & (b < 110)
    if name == "green":
        return (g > 150) & (r < 130) & (b < 130)
    if name == "cyan":
        return (g > 150) & (b > 150) & (r < 130)
    if name == "magenta":
        return (r > 150) & (b > 150) & (g < 150)
    if name == "navy":
        return (b > 90) & (b < 200) & (r < 60) & (g < 60)
    raise ValueError(name)


RGB = {"black": (0, 0, 0), "blue": (0, 0, 1), "red": (1, 0, 0), "green": (0, 1, 0), "cyan": (0, 1, 1),
       "magenta": (1, 0, 1), "navy": (0, 0, 0.5625)}


def inside(frame, shape, margin, legend=True):
    """Pixels inside the axes box, `margin` pixels away from the axis lines, outside the legend."""
    x0, x1, y0, y1 = frame.box
    m = np.zeros(shape, dtype=bool)
    m[y0 + margin:y1 - margin + 1, x0 + margin:x1 - margin + 1] = True
    if legend and frame.legend:
        lx0, lx1, ly0, ly1 = frame.legend
        m[ly0:ly1 + 1, lx0:lx1 + 1] = False
    return m


def canvas(base):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    h, w = base.shape[:2]
    f = plt.figure(figsize=(w / DPI, h / DPI), dpi=DPI)
    ax = f.add_axes([0, 0, 1, 1])
    ax.imshow(base, interpolation="none", extent=(0, w, h, 0))
    ax.set_xlim(0, w)
    ax.set_ylim(h, 0)
    ax.axis("off")
    return f, ax, plt


def finish(f, plt, name, pub):
    f.savefig(out / f"{name}_ours.png", dpi=DPI)
    plt.close(f)
    ours = np.array(Image.open(out / f"{name}_ours.png").convert("L"))
    Image.fromarray(np.dstack([np.array(Image.fromarray(pub).convert("L")), ours, ours]).astype(np.uint8)).save(out / f"{name}_overlay.png")


def stat(d):
    return d["mean"], d["sd"]


res = {"dpi": DPI, "figures": {}}

# ---------------------------------------------------------------------------------------------------------
# Fig. S1: AUC against the Tanimoto cutoff of the non-redundant sets, four series with error bars.
pub = np.array(Image.open(pub_dir / "figS1.png").convert("RGB"))
fr = Frame("figS1")
S1 = [("CRDs", "black", "CRD", "auc"), ("NCRDs", "green", "NCRD", "auc"),
      ("CRDs w/o ligand", "cyan", "CRD", "auc_without_ligand"), ("NCRDs w/o ligand", "magenta", "NCRD", "auc_without_ligand")]
cutoffs = nr["cutoffs"]
clean = pub.copy()
keep = inside(fr, pub.shape[:2], 24)
published = {}
for label, colour, kind, key in S1:
    m = colour_mask(pub, colour) & keep
    vals = []
    for c in cutoffs:
        cx = int(round(float(fr.px(c))))
        # The line on both sides of the error bar: the mean is where the line crosses the cutoff.
        ys = []
        for dx in (-40, -30, 30, 40):
            col = np.flatnonzero(m[:, cx + dx])
            if len(col):
                ys.append((dx, col.mean()))
        left = [y for dx, y in ys if dx < 0]
        right = [y for dx, y in ys if dx > 0]
        if c == cutoffs[0]:
            # no line to the left of the first point: extrapolate the right-hand slope
            y = right[0] - (right[1] - right[0]) * 3 if len(right) == 2 else np.nan
        elif c == cutoffs[-1]:
            y = left[1] + (left[1] - left[0]) * 3 if len(left) == 2 else np.nan
        else:
            y = (np.mean(left) + np.mean(right)) / 2 if left and right else np.nan
        vals.append(float(fr.y(y)))
    published[label] = vals
    clean[m] = 255
f, ax, plt = canvas(clean)
ours = {}
for label, colour, kind, key in S1:
    mean = [nr["kinds"][kind][f"{c:.1f}"][key]["mean"] for c in cutoffs]
    sd = [nr["kinds"][kind][f"{c:.1f}"][key]["sd"] for c in cutoffs]
    ours[label] = {"mean": mean, "sd": sd, "runs": [nr["kinds"][kind][f"{c:.1f}"][key]["runs"] for c in cutoffs]}
    y = np.array(mean)
    below = y < fr.limits()[1][0]
    ours[label]["points_outside_axis"] = int(below.sum())
    ax.errorbar(fr.px(cutoffs), fr.py(y), yerr=np.abs(np.array(sd) / fr.by), color=RGB[colour], linewidth=2.2, capsize=5,
                capthick=2.2, clip_on=True)
x0, x1, y0, y1 = fr.box
ax.set_clip_on(True)
finish(f, plt, "figS1", pub)
fields = []
for label, colour, kind, key in S1:
    for i, c in enumerate(cutoffs):
        fields.append({"name": f"{label}, Tc {c}", "expected": f"{published[label][i]:.3f}", "observed": ours[label]["mean"][i],
                       "tolerance": {"abs": 0.005}, "noise": {"runs": ours[label]["runs"][i]}})
res["figures"]["figS1"] = {"frame": fr.record(), "published": published, "ours": {k: {"mean": v["mean"], "sd": v["sd"]} for k, v in ours.items()},
                           "points_outside_axis": sum(v["points_outside_axis"] for v in ours.values()), "fields": fields,
                           "layout": {"drawn_on_published": True}}

# ---------------------------------------------------------------------------------------------------------
# Fig. S6: bars, INDI and the naive predictor of each measure (A to G), one panel per interaction type.
pub = np.array(Image.open(pub_dir / "figS6.png").convert("RGB"))
clean = pub.copy()
bars = ["INDI"] + [m[2] for m in MEASURES]
published, ours, frames, fields = {}, {}, {}, []
draw = []
for kind in ("CRD", "NCRD"):
    fr = Frame(f"figS6.{kind}")
    frames[kind] = fr.record()
    navy = colour_mask(pub, "navy")
    x0, x1, y0, y1 = fr.box
    vals = []
    for i in range(len(bars)):
        cx = int(round(float(fr.px(i + 1))))
        col = np.flatnonzero(navy[y0:y1, cx - 20:cx + 21].all(axis=1))
        vals.append(float(fr.y(y0 + col.min() - 1.5)))  # the bar's black outline is 2 px, its top edge the value
    published[kind] = dict(zip(bars, vals))
    k = cv["kinds"][kind]
    o = [k["subsets"]["all_measures"]["mean"]] + [k["naive"][key]["mean"] for key in KEYS]
    runs = [k["subsets"]["all_measures"]["runs"]] + [k["naive"][key]["runs"] for key in KEYS]
    ours[kind] = dict(zip(bars, o))
    # erase the published bars (fill and outline), keep the axes
    region = np.zeros(pub.shape[:2], dtype=bool)
    region[y0 + 3:y1 - 2, x0 + 20:int(fr.px(9)) + 1] = True
    clean[region] = 255
    draw.append((fr, o))
    for name, pv, ov, rr in zip(bars, vals, o, runs):
        fields.append({"name": f"{kind}s, {name}", "expected": f"{pv:.3f}", "observed": ov, "tolerance": {"abs": 0.005},
                       "noise": {"runs": rr}})
f, ax, plt = canvas(clean)
outside = 0
for fr, o in draw:
    base_px = float(fr.py(0.4))
    for i, v in enumerate(o):
        top = float(fr.py(max(v, 0.4)))
        outside += int(v < 0.4)
        ax.fill([fr.px(i + 0.6), fr.px(i + 1.4), fr.px(i + 1.4), fr.px(i + 0.6)], [base_px, base_px, top, top],
                facecolor=RGB["navy"], edgecolor="black", linewidth=0.36)
finish(f, plt, "figS6", pub)
res["figures"]["figS6"] = {"frame": frames, "published": published, "ours": ours, "points_outside_axis": outside, "fields": fields,
                           "layout": {"drawn_on_published": True}}

# ---------------------------------------------------------------------------------------------------------
# Fig. S7: ROC curves of INDI and of the best naive predictor, for each interaction type.
pub = np.array(Image.open(pub_dir / "figS7.png").convert("RGB"))
fr = Frame("figS7")
grid = np.linspace(0, 1, cv["roc_grid_points"])
S7 = [("CRDs", "blue", "CRD", None), ("NCRDs", "red", "NCRD", None),
      ("Chemical similarity (CRDs)", "black", "CRD", "chemical"), ("GO similarity (NCRDs)", "green", "NCRD", "go")]
clean = pub.copy()
published, ours, fields = {}, {}, []
for label, colour, kind, naive in S7:
    m = colour_mask(pub, colour) & inside(fr, pub.shape[:2], 24 if colour == "black" else 3)
    tpr = []
    for x in cv["fpr_points"]:
        cx = int(round(float(fr.px(x))))
        rows = np.flatnonzero(m[:, cx - 1:cx + 2].any(axis=1))
        tpr.append(float(fr.y(rows.mean())) if len(rows) else float("nan"))
    published[label] = tpr
    clean[m] = 255
    k = cv["kinds"][kind]
    curve = k["roc_naive"][naive] if naive else k["roc_indi"]
    runs = np.array(k["tpr_at_naive"][naive] if naive else k["tpr_at_indi"])
    ours[label] = {"curve": curve, "tpr_at": [round(float(v), 6) for v in runs.mean(axis=0)], "auc": (k["naive"][naive] if naive else k["subsets"]["all_measures"])["mean"]}
    for j, x in enumerate(cv["fpr_points"]):
        fields.append({"name": f"{label}, TPR at FPR {x}", "expected": f"{tpr[j]:.3f}", "observed": round(float(runs[:, j].mean()), 6),
                       "tolerance": {"abs": 0.005}, "noise": {"runs": runs[:, j].tolist()}})
f, ax, plt = canvas(clean)
for label, colour, kind, naive in S7:
    ax.plot(fr.px(grid), fr.py(ours[label]["curve"]), color=RGB[colour], linewidth=2.2, solid_joinstyle="round")
finish(f, plt, "figS7", pub)
res["figures"]["figS7"] = {"frame": fr.record(), "fpr_points": cv["fpr_points"], "published": published,
                           "ours": {k: {"tpr_at": v["tpr_at"], "auc": v["auc"]} for k, v in ours.items()},
                           "points_outside_axis": 0, "fields": fields, "layout": {"drawn_on_published": True}}

with open(out / "figures.json", "w") as fh:
    json.dump(res, fh, indent=1)
    fh.write("\n")
for name, r in res["figures"].items():
    print(name, json.dumps(r["frame"]), file=sys.stderr)
    print(" published", json.dumps(r["published"]), file=sys.stderr)
