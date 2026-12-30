"""Draw our curves on the published figures' pixel grids, overlay them, and score them.

Usage: figures.py PUBLISHED_DIR RUN_DIR LOU.json PUBLISHED_VALUES.json OUTDIR

RUN_DIR holds benchmark.json, benchmark_decisions.json, pdb186_decisions.json, lg_sweep.json and
weights.json from experiments.py, and akh.json from akh_occurrences.py. Writes OUTDIR/fig*_ours.png, fig*_overlay.png and scores.json.

ROC curves (Figs 3, 4, 5). The axis grid of each figure is fitted to its tick marks (0 to 100 % in
steps of 5 or 20; see GRID). Each published curve is picked out by its colour (hue, saturation and
value ranges in CLASSES), inside the plot and outside the legend. Our curve is drawn 2 px wide on a
blank canvas of the published size. The score is the smaller of two shares: published curve pixels
within TOL px of ours, and our pixels within TOL px of the published curve. Controls are scored
with the same code: another method's curve from the same run (wrong input), and our own curve with
a small error (near miss): moved by 1 point (1 % of the axis) up, down, left or right, its true
positive rate times 1.05 or 0.95, and moved up or down by 3 points. The pass mark of a curve is
PASS or 5 points above its best control, whichever is higher.

A pixel score cannot place a curve that lies further from the published one than a near miss does:
the near miss that happens to move it towards the published curve scores higher. So every scored
curve also gets a comparison in data units (tpr_gap in scores.json): the published true positive
rate, read as the median of the curve's pixels in a 1.2-point column of false positive rate, next
to ours at 5, 10, 15, 20, 25, 30, 40, 50 and 60 % false positives. build_results.py lets that
table decide the verdict of a curve whose pixel score does not clear its near misses.

Every picture is drawn on a copy of the published one (same size, same axes); scores.json records
that as "layout" for results.json. In fig*_ours.png each curve has the published colour and line
style; in fig*_overlay.png ours are thin solid lines in one contrasting colour per method, named
in a small key. A published legend entry with no curve of ours (DNA-Prot in Figs 4 and 5) is greyed
out in our render and a line above the legend says so.

Fig. 2 is compared as values; its pictures are for the eye and say so on themselves. Our weights
are in arbitrary units: panel A is scaled so that our largest pair weight is the colour bar's 150
(F2A vmax), panel B so that our tallest bar is the tallest published bar (F2B_TALLEST, 57.6, read
off the figure). Both constants are assumptions of fig2.a and fig2.b in results.json and are
written on the render and the overlay. Panel C is drawn on the published sequence track: our
occurrences of the four pairs on 1AKH chain A (run/akh.json) as boxes from the first to the second
residue of each pair, filled when a heavy atom of either residue is within 4.5 A of the DNA.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.colors as mc
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation, distance_transform_edt

import pssmdt

TOL = 2.0  # px; the figures are 600 px wide (about 4.4 px per percentage point)
PASS = 0.75  # exact-data curves of Fig. 5 (Lou et al.) score 0.78 to 0.97; dashed and dotted lines lose pixels in their gaps

# x pixel of FPR 0 and 100 %, y pixel of TPR 0 and 100 % (tick marks)
GRID = {
    "fig3": {"x0": 118.0, "x100": 554.0, "y0": 470.0, "y100": 33.5, "legend": (366, 359, 543, 462)},
    "fig4": {"x0": 122.5, "x100": 558.0, "y0": 470.0, "y100": 34.5, "legend": (301, 353, 564, 455)},
    "fig5": {"x0": 112.0, "x100": 547.0, "y0": 467.5, "y100": 32.5, "legend": (397, 340, 541, 461)},
}

# colour classes (hue in degrees, saturation, value) and the colour we draw each curve in
NAVY = {"h": (200, 270), "s": (0.25, 1.01), "v": (0.0, 0.80), "rgb": (40, 40, 120)}
DARKRED = {"h": (335, 15), "s": (0.40, 1.01), "v": (0.0, 0.75), "rgb": (110, 0, 0)}
ORANGE = {"h": (15, 45), "s": (0.55, 1.01), "v": (0.55, 1.01), "rgb": (230, 140, 40)}
PALEORANGE = {"h": (25, 65), "s": (0.18, 0.60), "v": (0.45, 1.01), "rgb": (200, 160, 80)}
GREEN = {"h": (90, 150), "s": (0.25, 1.01), "v": (0.0, 0.85), "rgb": (0, 100, 0)}
MAGENTA = {"h": (275, 335), "s": (0.25, 1.01), "v": (0.3, 1.01), "rgb": (200, 0, 200)}

CLASSES = {
    "fig3": {"ACC": NAVY, "AvePscore-20": DARKRED, "AvePscore-400": PALEORANGE, "Pscore-100": GREEN,
             "PSSM-DT": MAGENTA},
    "fig4": {"DNA-Prot": NAVY, "DNAbinder(dimension 400)": DARKRED, "DNAbinder(dimension 21)": PALEORANGE,
             "iDNA-Prot": GREEN, "PSSM-DT": MAGENTA},
    "fig5": {"DBPPred": NAVY, "DNA-Prot": DARKRED, "DNABIND": PALEORANGE, "DNAbinder": GREEN,
             "iDNA-Prot": MAGENTA, "PSSM-DT": ORANGE},
}
# Line style of each colour class in the published legends (dash lengths in px; None: solid), and
# the colour of our curve of that class in the overlay (not a colour the published figure uses)
for _spec, _dash, _over in ((NAVY, None, (0, 190, 255)), (DARKRED, (7, 4), (255, 105, 105)),
                            (PALEORANGE, (2, 3), (0, 0, 0)), (GREEN, (7, 3, 2, 3), (0, 205, 90)),
                            (MAGENTA, (7, 3, 2, 3, 2, 3), (110, 0, 190)), (ORANGE, None, (130, 70, 0))):
    _spec["dash"], _spec["overlay"] = _dash, _over
# Order of the entries in the published legends (top to bottom), to grey out an entry we do not draw
LEGEND_ROWS = {"fig3": ["ACC", "AvePscore-20", "AvePscore-400", "Pscore-100", "PSSM-DT"],
               "fig4": ["DNA-Prot", "DNAbinder(dimension 400)", "DNAbinder(dimension 21)", "iDNA-Prot", "PSSM-DT"],
               "fig5": ["DBPPred", "DNA-Prot", "DNABIND", "DNAbinder", "iDNA-Prot", "PSSM-DT"]}
FPRS = (5, 10, 15, 20, 25, 30, 40, 50, 60)  # where the published and our TPR are compared in data units


def load_png(path):
    return np.array(Image.open(path).convert("RGB"))


def masks(img, fig):
    """Colour mask of each curve. Halo pixels of a saturated line can look like a paler class, so a
    pale class loses pixels within 1 px of a saturated one. Also returns, per curve, the pixels
    where other curves could cover it (within TOL of their ink and not of its own)."""
    raw = {n: class_mask(img, spec, fig) for n, spec in CLASSES[fig].items()}
    strong = [n for n, spec in CLASSES[fig].items() if spec is not PALEORANGE]
    near_strong = binary_dilation(np.any([raw[n] for n in strong], axis=0), iterations=1)
    for n, spec in CLASSES[fig].items():
        if spec is PALEORANGE:
            raw[n] = raw[n] & ~near_strong
    hidden = {}
    for n in raw:
        others = np.any([raw[m] for m in raw if m != n], axis=0)
        hidden[n] = (distance_transform_edt(~others) <= TOL) & (distance_transform_edt(~raw[n]) > TOL)
    return raw, hidden


def class_mask(img, spec, fig):
    hsv = mc.rgb_to_hsv(img.astype(float) / 255)
    h, s, v = hsv[..., 0] * 360, hsv[..., 1], hsv[..., 2]
    lo, hi = spec["h"]
    hue = (h >= lo) & (h <= hi) if lo < hi else (h >= lo) | (h <= hi)
    m = hue & (s >= spec["s"][0]) & (s < spec["s"][1]) & (v >= spec["v"][0]) & (v < spec["v"][1])
    return m & plot_area(img.shape, fig)


def plot_area(shape, fig):
    g = GRID[fig]
    a = np.zeros(shape[:2], bool)
    a[int(g["y100"]) - 3:int(g["y0"]) + 3, int(g["x0"]) - 3:int(g["x100"]) + 3] = True
    x0, y0, x1, y1 = g["legend"]
    a[y0 - 2:y1 + 3, x0 - 2:x1 + 3] = False
    return a


def to_px(fig, fpr, tpr):
    g = GRID[fig]
    return (g["x0"] + (g["x100"] - g["x0"]) * np.asarray(fpr) / 100.0,
            g["y0"] + (g["y100"] - g["y0"]) * np.asarray(tpr) / 100.0)


def dashes(xs, ys, pattern):
    """Cut the polyline into the drawn pieces of a dash pattern (on, off, on, off ... in px)."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    seg = np.hypot(np.diff(xs), np.diff(ys))
    keep = seg > 0
    xs, ys, seg = np.r_[xs[0], xs[1:][keep]], np.r_[ys[0], ys[1:][keep]], seg[keep]
    cum = np.r_[0.0, np.cumsum(seg)]
    pieces, pos, k = [], 0.0, 0
    while pos < cum[-1]:
        end = min(pos + pattern[k % len(pattern)], cum[-1])
        if k % 2 == 0:
            inner = cum[(cum > pos) & (cum < end)]
            at = np.r_[pos, inner, end]
            pieces.append(list(zip(np.interp(at, cum, xs), np.interp(at, cum, ys))))
        pos, k = end, k + 1
    return pieces


def draw_lines(size, lines, width=2):
    """lines: [(xs, ys, rgb)] or [(xs, ys, rgb, dash pattern)] in pixel coordinates; returns an RGBA image."""
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for xs, ys, rgb, *dash in lines:
        if dash and dash[0]:
            for piece in dashes(xs, ys, dash[0]):
                d.line(piece, fill=tuple(rgb) + (255,), width=width)
        else:
            d.line(list(zip(np.asarray(xs, float), np.asarray(ys, float))), fill=tuple(rgb) + (255,), width=width)
    return im


def key_of_ours(size, fig, names):
    """A small key of our curves for the overlay, in the empty space under the diagonal."""
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    font = ImageFont.load_default(size=10)
    title = "our curves (thin, solid):"
    width = 38 + max(d.textlength(t, font=font) for t in [title] + list(names))
    lx0, ly0, lx1, ly1 = GRID[fig]["legend"]  # just above the published legend, under the diagonal
    x0, y1 = lx1 - width, ly0 - 6
    y0 = y1 - 12 * (len(names) + 1) - 4
    d.rectangle((x0, y0, x0 + width, y1), fill=(255, 255, 255, 235), outline=(120, 120, 120, 255))
    d.text((x0 + 4, y0 + 2), title, fill=(60, 60, 60, 255), font=font)
    for k, name in enumerate(names):
        y = y0 + 14 + 12 * k
        d.line((x0 + 5, y + 6, x0 + 27, y + 6), fill=CLASSES[fig][name]["overlay"] + (255,), width=2)
        d.text((x0 + 32, y), name, fill=(0, 0, 0, 255), font=font)
    return im


def mark_not_drawn(img, fig, names):
    """Grey out the published legend entries of curves we do not draw and say so above the legend."""
    if not names:
        return img
    out = img.copy()
    x0, y0, x1, y1 = GRID[fig]["legend"]
    rows = LEGEND_ROWS[fig]
    h = (y1 - y0) / len(rows)
    for n in names:
        k = rows.index(n)
        ya, yb = int(round(y0 + k * h)) + 2, int(round(y0 + (k + 1) * h)) - 1
        out[ya:yb, x0 + 3:x1 - 2] = (0.25 * out[ya:yb, x0 + 3:x1 - 2] + 0.75 * 255).astype(np.uint8)
    im = Image.fromarray(out)
    d = ImageDraw.Draw(im)
    font = ImageFont.load_default(size=10)
    note = ", ".join(names) + ": not rebuilt, no curve of ours"
    d.text((x1 - d.textlength(note, font=font) - 2, y0 - 15), note, fill=(110, 0, 0), font=font)
    return np.array(im)


def line_mask(size, xs, ys, fig):
    im = draw_lines(size, [(xs, ys, (0, 0, 0))])
    m = np.array(im)[..., 3] > 0
    return m & plot_area((size[1], size[0]), fig)


def two_way(pub, ours, hidden=None):
    """hidden: pixels where other curves may cover this one; our pixels there are not judged."""
    judged = ours if hidden is None else ours & ~hidden
    if pub.sum() == 0 or judged.sum() == 0:
        return {"published_near_ours": 0.0, "ours_near_published": 0.0, "score": 0.0}
    d_ours = distance_transform_edt(~ours)
    d_pub = distance_transform_edt(~pub)
    p = float(np.mean(d_ours[pub] <= TOL))
    o = float(np.mean(d_pub[judged] <= TOL))
    return {"published_near_ours": round(p, 4), "ours_near_published": round(o, 4), "score": round(min(p, o), 4)}


def blank_plot(img, fig):
    """The published figure with everything inside the plot (except the legend) painted white."""
    out = img.copy()
    g = GRID[fig]
    area = plot_area(img.shape, fig)
    area[:int(g["y100"]) + 1] = False  # keep the top frame line
    frame = img.mean(2) < 110
    long_rows = frame.sum(1) > 0.5 * img.shape[1]
    long_cols = frame.sum(0) > 0.5 * img.shape[0]
    keep = np.zeros_like(area)
    keep[long_rows] = True
    keep[:, long_cols] = True
    out[area & ~keep] = 255
    # the diagonal
    d = ImageDraw.Draw(im := Image.fromarray(out))
    x, y = to_px(fig, [0, 100], [0, 100])
    d.line(list(zip(x, y)), fill=(170, 150, 150), width=1)
    return np.array(im)


def compose(base, layer):
    im = Image.fromarray(base).convert("RGBA")
    im.alpha_composite(layer)
    return np.array(im.convert("RGB"))


def roc_figure(fig, pub_img, curves, controls, outdir):
    """curves: {name: (fpr, tpr)} ours (None: not attempted); controls: {name: [(cname, kind, (fpr, tpr))]}."""
    h, w = pub_img.shape[:2]
    res = {}
    lines_ours, lines_over = [], []
    pmasks, hidden = masks(pub_img, fig)
    for name, spec in CLASSES[fig].items():
        cur = curves.get(name)
        if cur is None:
            continue
        xs, ys = to_px(fig, *cur)
        lines_ours.append((xs, ys, spec["rgb"], spec["dash"]))
        lines_over.append((xs, ys, spec["overlay"]))
        pub = pmasks[name]
        r = two_way(pub, line_mask((w, h), xs, ys, fig), hidden[name])
        r["controls"] = []
        for cname, kind, (cf, ct) in controls.get(name, []):
            cx, cy = to_px(fig, cf, ct)
            r["controls"].append({"name": cname, "kind": kind,
                                  "score": two_way(pub, line_mask((w, h), cx, cy, fig), hidden[name])["score"]})
        best = max(c["score"] for c in r["controls"]) if r["controls"] else 0.0
        r.update({"tolerance_px": TOL, "published_pixels": int(pub.sum()),
                  "threshold": round(max(PASS, best + 0.05), 4),
                  "tpr_gap": tpr_gaps(pmasks, fig, name, cur)})
        res[name] = r
    ours = compose(mark_not_drawn(blank_plot(pub_img, fig), fig, [n for n in CLASSES[fig] if curves.get(n) is None]),
                   draw_lines((w, h), lines_ours))
    over = compose(pub_img, draw_lines((w, h), lines_over, width=1))
    over = compose(over, key_of_ours((w, h), fig, [n for n in CLASSES[fig] if curves.get(n) is not None]))
    assert ours.shape == pub_img.shape and over.shape == pub_img.shape
    Image.fromarray(ours).save(Path(outdir) / f"{fig}_ours.png")
    Image.fromarray(over).save(Path(outdir) / f"{fig}_overlay.png")
    return res


def shifted(cur, dy, dx=0.0, factor=1.0):
    f, t = cur
    return (np.clip(np.asarray(f) + dx, 0, 100), np.clip(np.asarray(t) * factor + dy, 0, 100))


def roc_of(y, dec):
    f, t = pssmdt.roc_curve_points(np.asarray(y), np.asarray(dec))
    return (f, t)


def with_controls(curves, name, wrong_name):
    cur = curves[name]
    return [(f"our {wrong_name} curve", "wrong_input", curves[wrong_name]),
            ("TPR + 1 point", "near_miss", shifted(cur, 1)),
            ("TPR - 1 point", "near_miss", shifted(cur, -1)),
            ("FPR + 1 point", "near_miss", shifted(cur, 0, 1)),
            ("FPR - 1 point", "near_miss", shifted(cur, 0, -1)),
            ("TPR x 1.05", "near_miss", shifted(cur, 0, 0, 1.05)),
            ("TPR x 0.95", "near_miss", shifted(cur, 0, 0, 0.95)),
            ("TPR + 3 points", "near_miss", shifted(cur, 3)),
            ("TPR - 3 points", "near_miss", shifted(cur, -3))]


# ---------------------------------------------------------------- Fig. 1

def fig1(pub_img, sweep, pubvals, outdir):
    fr = pubvals["fig1"]["frame_px"]
    left, right, top, bottom = fr
    px = lambda x: left + (right - left) * np.asarray(x) / 16.0
    py = lambda v: bottom - (np.asarray(v) - 0.40) / 0.60 * (bottom - top)
    lg = [r["LG"] for r in sweep]
    accs = [r["ACC"] for r in sweep]
    mccs = [r["MCC"] for r in sweep]
    h, w = pub_img.shape[:2]

    def layer(colour_acc, colour_mcc, width):
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for vals, col, marker in ((accs, colour_acc, "s"), (mccs, colour_mcc, "o")):
            pts = list(zip(px(lg), py(vals)))
            d.line(pts, fill=col + (255,), width=width)
            for x, y in pts:
                box = (x - 4, y - 4, x + 4, y + 4)
                (d.rectangle if marker == "s" else d.ellipse)(box, fill=col + (255,))
        return im

    base = pub_img.copy()
    inner = np.zeros(base.shape[:2], bool)
    inner[top + 2:bottom - 1, left + 2:right - 1] = True
    leg = (base.mean(2) < 250) & inner
    # keep the legend (top right box) and paint the rest of the plot white
    ys, xs = np.nonzero(leg)
    lx0 = left + (right - left) * 0.70
    keep = np.zeros_like(inner)
    keep[top: top + 75, int(lx0):right] = True
    base[inner & ~keep] = 255
    ours = compose(base, layer((0, 0, 0), (255, 0, 0), 1))
    over = compose(pub_img, layer((0, 160, 255), (0, 200, 0), 1))
    # a key of ours in the empty band under the curves (0.42 to 0.49 on the y axis)
    key = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    kd = ImageDraw.Draw(key)
    font = ImageFont.load_default(size=11)
    kx, ky = float(px(8.2)), float(py(0.49))
    kd.rectangle((kx, ky, kx + 150, ky + 34), fill=(255, 255, 255, 235), outline=(120, 120, 120, 255))
    for k, (name, col, marker) in enumerate((("our run: ACC", (0, 160, 255), "s"), ("our run: MCC", (0, 200, 0), "o"))):
        y = ky + 9 + 15 * k
        kd.line((kx + 6, y, kx + 36, y), fill=col + (255,), width=1)
        (kd.rectangle if marker == "s" else kd.ellipse)((kx + 17, y - 4, kx + 25, y + 4), fill=col + (255,))
        kd.text((kx + 44, y - 6), name, fill=(0, 0, 0, 255), font=font)
    over = compose(over, key)
    assert ours.shape == pub_img.shape and over.shape == pub_img.shape
    Image.fromarray(ours).save(Path(outdir) / "fig1_ours.png")
    Image.fromarray(over).save(Path(outdir) / "fig1_overlay.png")


# ---------------------------------------------------------------- Fig. 2

AA = pssmdt.AMINO_ACIDS
# Fig. 2A: the 20 x 20 grid spans these pixels (cell edges fitted to the axis letters)
F2A = {"x0": 28.0, "x1": 273.0, "y0": 23.0, "y1": 275.0, "vmax": 150.0}
# Fig. 2B: bar chart axes (y pixel of weights 0 and 60, from the tick marks), the x centre of each
# lg group (bars 11 px wide, groups 55 px apart), the plot interior and the legend box
F2B = {"y0": 544.0, "y60": 380.0, "x_lg": [55.5, 110.5, 165.5, 220.5, 275.5], "bar_w": 11.0,
       "inner": (30, 326, 301, 543), "legend": (55, 328, 126, 396)}


F2B_TALLEST = 57.6  # the tallest published bar of panel B, (R,R) at lg 4, read off the figure
# Fig. 2C: the published sequence track of 1AKH chain A (61 letters from x_first to x_last), the y
# centre of the row of each pair (read off the row labels), and the area under the track that holds
# the published boxes
F2C = {"x_first": 324.0, "x_last": 591.0, "residues": 61, "rows": {"RR": 56, "RP": 72, "PR": 88, "AR": 105},
       "half_height": 5, "boxes": (324, 46, 598, 115)}
# Panel D of Fig. 2 is not redrawn (a drawing of a structure)
F2_NOT_OURS = {"D": (312, 116, 598, 572)}


def panel_c(size, occurrences, overlay):
    """Our occurrences on the published sequence track of panel C: one box per occurrence, from the
    first to the second residue of the pair, in the pair's row. Render: filled when either residue
    has a heavy atom within 4.5 A of the DNA, hollow when not, with the pair written as the
    published boxes write it (R*R: one residue between). Overlay: green outlines."""
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    font = ImageFont.load_default(size=9)
    pitch = (F2C["x_last"] - F2C["x_first"]) / F2C["residues"]
    hh = F2C["half_height"]
    for o in occurrences:
        i1, i2 = o["positions"]
        y = F2C["rows"][o["pair"]]
        box = (F2C["x_first"] + (i1 - 1) * pitch, y - hh, F2C["x_first"] + i2 * pitch, y + hh)
        name = o["pair"][0] + "*" * (o["lg"] - 1) + o["pair"][1]
        if overlay:
            d.rectangle(box, outline=(0, 200, 0, 255), width=2)
            continue
        d.rectangle(box, fill=(186, 200, 141, 255) if o["contacts_dna"] else (255, 255, 255, 255), outline=(60, 70, 30, 255))
        label = f"{name} {i1}-{i2}"
        tx = box[2] + 3 if box[2] + 3 + d.textlength(label, font=font) < size[0] - 2 else box[0] - 3 - d.textlength(label, font=font)
        d.text((tx, y - 6), label, fill=(0, 0, 0, 255), font=font)
    note = "green boxes: ours" if overlay else "ours; hollow: more than 4.5 A from the DNA"
    d.text((F2C["x_first"] + 60, F2C["rows"]["RP"] - 6), note, fill=(0, 130, 0, 255) if overlay else (90, 0, 0, 255), font=font)
    return lay


def fig2(pub_img, weights, akh, outdir):
    """Returns what the render cannot show: how many of panel B's 20 weights are below the axis."""
    P = np.asarray(weights["pair_weights"])
    scale = F2A["vmax"] / P.max()  # our weights in units of our largest pair weight x 150
    h, w = pub_img.shape[:2]
    base = pub_img.copy()
    cw = (F2A["x1"] - F2A["x0"]) / 20
    chh = (F2A["y1"] - F2A["y0"]) / 20
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(20):
        for j in range(20):
            g = int(round(255 * (1 - min(P[i, j] * scale, F2A["vmax"]) / F2A["vmax"])))
            box = (F2A["x0"] + 1 + j * cw, F2A["y0"] + 1 + i * chh, F2A["x0"] + (j + 1) * cw, F2A["y0"] + (i + 1) * chh)
            d.rectangle(box, fill=(g, g, g, 255))
    # panel B: our weights of the paper's top four pairs, scaled like panel A. The published axis
    # starts at 0, so a negative weight has no bar: it gets a hollow triangle on the baseline.
    W = weights["paper_top4_by_lg"]
    cols = {"RR": (0, 0, 0), "RP": (255, 0, 0), "PR": (0, 0, 255), "AR": (255, 0, 255)}
    unit = (F2B["y0"] - F2B["y60"]) / 60.0
    wscale = F2B_TALLEST / max(max(v) for v in W.values())  # tallest of our bars = tallest published bar
    blay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blay)
    olay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(olay)
    below = 0
    for k, pair in enumerate(["RR", "RP", "PR", "AR"]):
        for l in range(5):
            xc = F2B["x_lg"][l] + (k - 1.5) * F2B["bar_w"]
            x0, x1 = xc - F2B["bar_w"] / 2, xc + F2B["bar_w"] / 2 - 1
            if W[pair][l] < 0:
                below += 1
                tri = [(x0 + 1, F2B["y0"] - 9), (x1 - 1, F2B["y0"] - 9), ((x0 + x1) / 2, F2B["y0"] - 1)]
                bd.polygon(tri, outline=cols[pair] + (255,))
                od.polygon(tri, outline=(0, 160, 0, 255))
                continue
            top = F2B["y0"] - W[pair][l] * wscale * unit
            bd.rectangle((x0, top, x1, F2B["y0"]), fill=cols[pair] + (255,))
            od.rectangle((x0, top, x1, top + 1), fill=(0, 200, 0, 255))
    font = ImageFont.load_default(size=10)
    small = ImageFont.load_default(size=9)
    note = (f"Triangle: a weight of ours below 0, off this axis ({below} of 20). Ours are in arbitrary units: "
            f"(A) our largest pair weight is drawn as {F2A['vmax']:g}, (B) our tallest bar at {F2B_TALLEST:g}, "
            "the tallest published bar.")
    room = F2B["inner"][2] - (F2B["legend"][2] + 6) - 2  # from the legend to the right edge of the axes
    lines, cur = [], ""
    for word in note.split():
        if cur and bd.textlength(cur + " " + word, font=small) > room:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    lines.append(cur)
    for dd, col in ((bd, (60, 60, 60, 255)), (od, (0, 110, 0, 255))):
        for k, line in enumerate(lines):
            dd.text((F2B["legend"][2] + 6, F2B["legend"][1] + 1 + 10 * k), line, fill=col, font=small)
    # ours: panels A and B replaced; C and D are the published ones, greyed out and labelled
    base[int(F2A["y0"]) + 1:int(F2A["y1"]), int(F2A["x0"]) + 1:int(F2A["x1"])] = 255
    x0, y0, x1, y1 = F2B["inner"]
    keep = base[F2B["legend"][1]:F2B["legend"][3], F2B["legend"][0]:F2B["legend"][2]].copy()
    base[y0:y1, x0:x1] = 255
    base[F2B["legend"][1]:F2B["legend"][3], F2B["legend"][0]:F2B["legend"][2]] = keep
    x0, y0, x1, y1 = F2C["boxes"]
    base[y0:y1, x0:x1] = 255  # the published boxes of panel C; the track and the row labels stay
    for x0, y0, x1, y1 in F2_NOT_OURS.values():
        base[y0:y1, x0:x1] = (0.25 * base[y0:y1, x0:x1] + 0.75 * 235).astype(np.uint8)
    ours = Image.fromarray(base).convert("RGBA")
    ours.alpha_composite(lay)
    ours.alpha_composite(blay)
    od2 = ImageDraw.Draw(ours)
    big = ImageFont.load_default(size=13)
    for name, (x0, y0, x1, y1) in F2_NOT_OURS.items():
        od2.rectangle((x0, y0, x1, y1), outline=(150, 150, 150, 255))
        od2.text((x0 + 6, y1 - 20), f"({name}) published, not redrawn", fill=(90, 0, 0, 255), font=big)
    ours.alpha_composite(panel_c((w, h), akh["occurrences"], overlay=False))
    ours = ours.convert("RGB")
    assert ours.size == (w, h)
    ours.save(Path(outdir) / "fig2_ours.png")
    # overlay. Panel A in two channels: red carries the published heat map, green and blue carry
    # ours, so a cell that is dark only in the paper shows cyan, one dark only in ours shows red and
    # one dark in both shows grey to black. Panel B: our bar tops as green ticks, our negative
    # weights as green triangles, over the published bars.
    over = pub_img.copy()
    ya, yb, xa, xb = int(F2A["y0"]) + 1, int(F2A["y1"]), int(F2A["x0"]) + 1, int(F2A["x1"])
    mine = np.array(Image.alpha_composite(Image.new("RGBA", (w, h), (255, 255, 255, 255)), lay).convert("L"))
    over[ya:yb, xa:xb, 0] = pub_img[ya:yb, xa:xb].mean(2).astype(np.uint8)
    over[ya:yb, xa:xb, 1] = mine[ya:yb, xa:xb]
    over[ya:yb, xa:xb, 2] = mine[ya:yb, xa:xb]
    over = Image.fromarray(over).convert("RGBA")
    over.alpha_composite(olay)
    od3 = ImageDraw.Draw(over)
    od3.text((F2A["x0"], F2A["y1"] + 22), "cyan: dark only in the paper; red: dark only in ours", fill=(90, 0, 0, 255), font=font)
    over.alpha_composite(panel_c((w, h), akh["occurrences"], overlay=True))
    over.convert("RGB").save(Path(outdir) / "fig2_overlay.png")
    return {"panel_b_weights_below_axis": below, "panel_b_weights": 20,
            "panel_a_scale": {"our_largest_pair_weight": float(P.max()), "drawn_as": F2A["vmax"]},
            "panel_b_scale": {"our_largest_weight_of_the_four_pairs": float(max(max(v) for v in W.values())),
                              "drawn_as": F2B_TALLEST},
            "panel_c_occurrences_drawn": len(akh["occurrences"])}


def tpr_gaps(m, fig, name, cur):
    """Published TPR (median of the curve's pixels in a 1.2-point FPR column) against ours, at set FPRs.
    m: the colour masks of the published figure (masks()). Pixels within 4 px of the frame are left
    out (the frame has the colour of one of the curves), and a column needs 3 pixels to be read."""
    g = GRID[fig]
    ys, xs = np.nonzero(m[name])
    inside = (ys > g["y100"] + 4) & (ys < g["y0"] - 4) & (xs > g["x0"] + 4) & (xs < g["x100"] - 4)
    ys, xs = ys[inside], xs[inside]
    fpr = (xs - g["x0"]) / (g["x100"] - g["x0"]) * 100
    tpr = (ys - g["y0"]) / (g["y100"] - g["y0"]) * 100
    out = []
    for b in FPRS:
        sel = np.abs(fpr - b) < 0.6
        if sel.sum() >= 3:
            p, o = float(np.median(tpr[sel])), float(np.interp(b, cur[0], cur[1]))
            out.append({"fpr": b, "published_tpr": round(p, 1), "our_tpr": round(o, 1), "ours_minus_published": round(o - p, 1)})
    return out


def main(pubdir, run, lou_json, pubvals_json, outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    pub = {k: load_png(Path(pubdir) / f"{k}.png") for k in ("fig1", "fig2", "fig3", "fig4", "fig5")}
    run = Path(run)
    lou = json.loads(Path(lou_json).read_text())
    pubvals = json.loads(Path(pubvals_json).read_text())
    bd = json.loads((run / "benchmark_decisions.json").read_text())
    ind = json.loads((run / "pdb186_decisions.json").read_text())
    idna = json.loads((run / "idna_prot_decisions.json").read_text())
    scores = {}

    ours3 = {name: roc_of(bd["label"], bd[name]) for name in ("ACC", "AvePscore-20", "AvePscore-400", "Pscore-100", "PSSM-DT")}
    c3 = {"PSSM-DT": with_controls(ours3, "PSSM-DT", "AvePscore-20")}
    for n in ("ACC", "AvePscore-20", "AvePscore-400", "Pscore-100"):
        c3[n] = with_controls(ours3, n, "PSSM-DT")
    scores["fig3"] = roc_figure("fig3", pub["fig3"], ours3, c3, out)

    ours4 = {"PSSM-DT": ours3["PSSM-DT"], "DNAbinder(dimension 21)": ours3["AvePscore-20"],
             "DNAbinder(dimension 400)": ours3["AvePscore-400"],
             "iDNA-Prot": roc_of(idna["benchmark"]["label"], idna["benchmark"]["iDNA-Prot"])}
    c4 = {"PSSM-DT": with_controls(ours4, "PSSM-DT", "DNAbinder(dimension 21)"),
          "DNAbinder(dimension 21)": with_controls(ours4, "DNAbinder(dimension 21)", "PSSM-DT"),
          "DNAbinder(dimension 400)": with_controls(ours4, "DNAbinder(dimension 400)", "PSSM-DT"),
          "iDNA-Prot": with_controls(ours4, "iDNA-Prot", "PSSM-DT")}
    scores["fig4"] = roc_figure("fig4", pub["fig4"], ours4, c4, out)

    ours5 = {n: (np.asarray(lou["roc"][n]["fpr"]), np.asarray(lou["roc"][n]["tpr"])) for n in ("DBPPred", "DNAbinder", "DNABIND")}
    ours5["PSSM-DT"] = roc_of(ind["label"], ind["PSSM-DT"])
    ours5["iDNA-Prot"] = roc_of(idna["pdb186"]["label"], idna["pdb186"]["iDNA-Prot"])
    c5 = {"PSSM-DT": with_controls(ours5, "PSSM-DT", "DBPPred"),
          "DBPPred": with_controls(ours5, "DBPPred", "DNABIND"),
          "DNABIND": with_controls(ours5, "DNABIND", "DNAbinder"),
          "DNAbinder": with_controls(ours5, "DNAbinder", "DNABIND"),
          "iDNA-Prot": with_controls(ours5, "iDNA-Prot", "DBPPred")}
    scores["fig5"] = roc_figure("fig5", pub["fig5"], ours5, c5, out)

    fig1(pub["fig1"], json.loads((run / "lg_sweep.json").read_text()), pubvals, out)
    scores["fig2"] = fig2(pub["fig2"], json.loads((run / "weights.json").read_text()),
                          json.loads((run / "akh.json").read_text()), out)
    # every picture is the published one with our series drawn on it: same size, same axes
    scores["layout"] = {}
    for k in ("fig1", "fig2", "fig3", "fig4", "fig5"):
        for kind in ("ours", "overlay"):
            im = Image.open(out / f"{k}_{kind}.png")
            assert im.size == (pub[k].shape[1], pub[k].shape[0]), (k, kind, im.size)
        scores["layout"][k] = {"drawn_on_published": True, "size_px": [int(pub[k].shape[1]), int(pub[k].shape[0])]}
    (out / "scores.json").write_text(json.dumps(scores, indent=1) + "\n")
    for f in ("fig3", "fig4", "fig5"):
        for n, r in scores[f].items():
            print(f, n, r["score"], [c["score"] for c in r["controls"]], r["threshold"])


if __name__ == "__main__":
    main(*sys.argv[1:6])
