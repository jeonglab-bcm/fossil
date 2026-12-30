#!/usr/bin/env python3
"""Score our Kaplan-Meier and ROC curves against the published figure panels, pixel by pixel.

  score_figures.py PANELS_JSON CURVES_DIR PUBLISHED_DIR OUT_DIR

For each panel (panels.json): the pixel-to-data map is fitted to the panel's tick marks, and the
run stops when a tick is further from the fitted line than the scoring tolerance; the published
curves are found by colour inside the axes box, outside the legend and inset boxes that
panels.json lists ("mask", measured once on the published figure), and, where a panel draws
several curves in one colour, split by line type (solid, dashed, dotted: the size of the
connected pieces of ink, "linetypes"); our curves are drawn on the same grid at the published
line width; both are scored two ways (share of published curve pixels within TOL px of ours, and
of ours within TOL px of the published), per colour and line type, so a curve only matches its
own published curve. The same is done for each negative control; a control whose curves are
pixel for pixel ours is left out and named in "skipped_controls". The near-miss controls are
two-sided: survival (or the true positive rate) times 0.95 and times 1.05, and a shift of 1% of
the x axis to the right and to the left. Writes
OUT_DIR/pixel_scores.json, and per figure fig<N>_ours.png (the published figure with every
published curve erased and ours drawn in the published colours and line types, the bars of
an AUC inset redrawn at our AUCs, and the p-value line of a panel's title replaced by the
log-rank p of our curves, read from CURVES_DIR/../models.json) and fig<N>_overlay.png (cyan:
only in the paper; red: only ours; black: both; dashed and dotted published curves are shown
with their gaps closed, as they are scored; the outline of each of our inset bars in red over
the published bar).

The censor marks of a Kaplan-Meier panel are scored with their curve: the published crosses
are drawn in the curve's colour and touch it, so they are part of the published ink of that
colour. "without_censor_marks" in pixel_scores.json gives the score when ours is drawn without
its marks, which shows how much of the score the marks carry.
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

TOL = 2          # px at 600 dpi (the repository's tolerance)
DARK = 110       # grey level below which a pixel is ink for the axes and ticks
SAT = 60         # max-min channel spread above which a pixel is coloured


def clusters(idx):
    out = []
    for i in idx:
        if out and i - out[-1][-1] <= 2:
            out[-1].append(i)
        else:
            out.append([i])
    return [(c[0] + c[-1]) / 2 for c in out]


def fit_axis(pos, vals, skip=()):
    """Fit pixel = a * value + b to the tick marks. A tick hidden under a curve is skipped: ticks
    are equally spaced, so each found tick takes the value of its place in the sequence. Ticks
    whose value is in skip (a tick the published figure draws off the even spacing of the others)
    are left out of the fit; their distance from the fitted line is returned."""
    if len(pos) > len(vals) or len(pos) < 3:
        raise SystemExit(f"found {len(pos)} ticks, expected {len(vals)}")
    if len(pos) < len(vals):
        step = (pos[-1] - pos[0]) / (len(vals) - 1)
        idx = [int(round((q - pos[0]) / step)) for q in pos]
        vals = [vals[i] for i in idx]
    used = [(v, q) for v, q in zip(vals, pos) if v not in skip]
    a, b = np.polyfit([v for v, _ in used], [q for _, q in used], 1)
    # rounded so that last-digit differences between BLAS builds cannot move a drawn pixel
    a, b = round(float(a), 4), round(float(b), 3)
    resid = float(np.max(np.abs(np.polyval([a, b], [v for v, _ in used]) - np.array([q for _, q in used]))))
    off = [{"value": v, "offset_px": round(float(q - (a * v + b)), 2)} for v, q in zip(vals, pos) if v in skip]
    return a, b, resid, off


def calibrate(grey, box, xt, yt, xskip=()):
    x0, x1, y0, y1 = box
    dark = grey < DARK
    strip = dark[y1 + 6:y1 + 22, x0 - 15:x1 + 15]
    xs = clusters(np.where(strip.sum(0) >= 10)[0] + x0 - 15)
    left = dark[y0 - 15:y1 + 15, x0 - 22:x0 - 6]
    ys = clusters(np.where(left.sum(1) >= 10)[0] + y0 - 15)
    ax = fit_axis(xs, xt, xskip)
    ay = fit_axis(ys, sorted(yt, reverse=True))
    return ax, ay


def is_black(c):
    return max(c) < 60


def series_masks(rgb, grey, box, colours, masks, maxdist=110):
    """Published ink per colour inside the axes box, outside the masked boxes. A black series (the
    Desmedt curves of Fig. 5I) is the dark unsaturated ink there: the legend and the inset are
    masked and the frame is outside the region, so nothing else in the region is black."""
    x0, x1, y0, y1 = box
    region = np.zeros(rgb.shape[:2], bool)
    region[y0 + 4:y1 - 3, x0 + 4:x1 - 3] = True
    for (a, b, c, d) in masks:
        region[max(0, c - 6):d + 7, max(0, a - 6):b + 7] = False
    px = rgb.astype(int)
    sat = px.max(2) - px.min(2)
    out = {}
    col = [k for k in colours if not is_black(colours[k])]
    if col:
        ref = np.array([colours[k] for k in col])
        dist = np.sqrt(((px[:, :, None, :] - ref[None, None]) ** 2).sum(-1))
        near = dist.argmin(-1)
        ok = region & (sat > SAT) & (dist.min(-1) < maxdist)
        for i, k in enumerate(col):
            out[k] = ok & (near == i)
    for k in colours:
        if is_black(colours[k]):
            out[k] = region & (grey < DARK) & (sat < SAT)
    return {k: out[k] for k in colours}, region


def split_linetypes(mask, spec):
    """Split one colour's ink by line type. spec: {"dotted": [lo, hi], "dashed": [lo, hi], "solid":
    [lo, hi]}, the range of the larger side (px) of a connected piece of ink of that line type,
    read once from the published figure. A piece smaller than every range (a speck of mixed colour
    where two curves cross) belongs to no curve and is returned as "specks"."""
    lab, n = ndimage.label(mask, structure=np.ones((3, 3), int))
    ext = np.zeros(n + 1, int)
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        ext[i] = max(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start)
    out = {}
    taken = np.zeros(n + 1, bool)
    for style, (lo, hi) in spec.items():
        pick = (ext >= lo) & (ext <= hi)
        pick[0] = False
        taken |= pick
        out[style] = pick[lab]
    taken[0] = True
    out["specks"] = (~taken)[lab]
    return out


def read_curves(path):
    rows = list(csv.DictReader(open(path)))
    return rows


def km_paths(rows, ax, ay, scale=1.0):
    """Polylines and censor marks of Kaplan-Meier step curves, in pixels, per group. Times are
    multiplied by scale (365 for panels drawn in days)."""
    groups = {}
    for r in rows:
        groups.setdefault(r["group"], []).append(r)
    out = {}
    X = lambda t: ax[0] * t + ax[1]
    Y = lambda s: ay[0] * s + ay[1]
    for g, rs in groups.items():
        pts = [(X(0.0), Y(1.0))]
        s_prev = 1.0
        marks = []
        for r in rs:
            t, s = float(r["time"]) * scale, float(r["surv"])
            pts.append((X(t), Y(s_prev)))
            pts.append((X(t), Y(s)))
            if int(float(r["n_censor"])) > 0:
                marks.append((X(t), Y(s)))
            s_prev = s
        out[g] = (pts, marks)
    return out


def roc_paths(rows, ax, ay):
    pts = [(ax[0] * float(r["fpr"]) + ax[1], ay[0] * float(r["tpr"]) + ay[1]) for r in rows]
    return {"all": (pts, [])}


def draw(shape, paths, width, mark):
    im = Image.new("L", (shape[1], shape[0]), 0)
    d = ImageDraw.Draw(im)
    for pts, marks in paths:
        d.line(pts, fill=255, width=width, joint="curve")
        for (x, y) in marks:
            d.line([(x - mark, y), (x + mark, y)], fill=255, width=max(2, width - 1))
            d.line([(x, y - mark), (x, y + mark)], fill=255, width=max(2, width - 1))
    return np.asarray(im) > 0


def dash_path(pts, on, off):
    """Cut a polyline into the drawn pieces of a dashed line: on px drawn, off px skipped."""
    out, cur, draw, left = [], [pts[0]], True, on
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        seg = float(np.hypot(x1 - x0, y1 - y0))
        done = 0.0
        while seg - done > left:
            done += left
            q = (x0 + (x1 - x0) * done / seg, y0 + (y1 - y0) * done / seg)
            if draw:
                cur.append(q)
                out.append(cur)
            cur, draw = [q], not draw
            left = on if draw else off
        left -= seg - done
        if draw:
            cur.append((x1, y1))
    if draw and len(cur) > 1:
        out.append(cur)
    return out


def draw_styled(shape, pts, width, dash):
    im = Image.new("L", (shape[1], shape[0]), 0)
    d = ImageDraw.Draw(im)
    for piece in ([pts] if dash is None else dash_path(pts, *dash)):
        if len(piece) > 1:
            d.line(piece, fill=255, width=width, joint="curve")
    return np.asarray(im) > 0


def roc_auc(rows):
    f = [float(r["fpr"]) for r in rows]
    t = [float(r["tpr"]) for r in rows]
    return float(sum((f[i + 1] - f[i]) * (t[i + 1] + t[i]) / 2 for i in range(len(f) - 1)))


def redraw_inset(canvas, grey, inset, curves):
    """Replace the bars of an AUC inset by bars at our AUCs (the area under our ROC curve files),
    on the inset's own axis: its tick marks give the pixel-to-AUC map. The published bar is erased
    from its top to the axis and ours is drawn in its colour with the black outline."""
    axx = inset["axis_x"]
    ys = clusters(np.where((grey[inset["y"][0]:inset["y"][1], axx - 14:axx - 3] < DARK).sum(1) >= 6)[0] + inset["y"][0])
    a, b, resid, _ = fit_axis(ys, sorted(inset["ticks"], reverse=True))
    if resid > TOL:
        raise SystemExit(f"inset axis: tick fit residual {resid:.2f} px is above the {TOL} px tolerance")
    base = int(round(b))
    out = []
    for bar in inset["bars"]:   # erase every published bar first: neighbours share an outline
        x0, x1 = bar["x"]
        col = grey[:, (x0 + x1) // 2]
        top = base
        while top > inset["y"][0] and col[top - 1] < 250:
            top -= 1
        canvas[top - 3:base + 3, x0 - 5:x1 + 6] = 255
        out.append({"file": bar["file"], "published_bar_height": round(float((base - top) / -a), 3)})
    for bar, o in zip(inset["bars"], out):
        x0, x1 = bar["x"]
        o["our_auc"] = round(roc_auc(read_curves(curves / bar["file"])), 4)
        yt = int(round(a * o["our_auc"] + b))
        canvas[yt:base + 2, x0 - 2:x1 + 3] = 0
        o["_rect"] = (x0 - 2, x1 + 2, yt, base + 1)
        canvas[yt + 3:base - 1, x0 + 1:x1] = bar["colour"]
    return out


def model_value(models, path):
    node = models
    for part in path.split("."):
        node = node[part]
    return None if node in (None, "NA") else float(node)


def p_text(p):
    """The log-rank p of our curves as a title line: three significant digits, as the paper prints."""
    if p is None:
        return "no p: one group"
    if p >= 1e-3:
        return f"p={p:.3g}"
    mant, exp = f"{p:.2e}".split("e")
    return f"p={mant}e{int(exp)}"


def retitle(canvas, grey, box, p):
    """Replace the p-value line of a panel's title (the last line of text above the axes box) by
    the p of our curves, at the published place and height. The glyphs are Pillow's built-in font,
    thresholded to black and white so that no anti-aliasing depends on the platform."""
    x0, x1, y0, _ = box
    top = max(0, y0 - 170)
    frame = y0 - 8 + int(np.argmax((grey[y0 - 8:y0 + 5, x0 + 50:x1 - 50] < DARK).mean(1) > 0.9))   # top row of the frame
    dark = grey[top:frame - 1, x0:x1] < DARK
    rows = np.where(dark.sum(1) > 0)[0]
    lines = [[rows[0], rows[0]]]
    for r in rows[1:]:
        if r - lines[-1][1] <= 3:
            lines[-1][1] = r
        else:
            lines.append([r, r])
    if len(lines) != 2:
        raise SystemExit(f"title above the box at {box}: {len(lines)} lines of text found, expected 2")
    r0, r1 = top + lines[-1][0], top + lines[-1][1]
    cols = np.where(dark[r0 - top:r1 - top + 1].sum(0) > 0)[0] + x0
    published = (int(cols[0]), int(cols[-1]), int(r0), int(r1))
    canvas[r0 - 4:min(r1 + 5, frame - 1), cols[0] - 6:cols[-1] + 7] = 255
    text = p_text(p)
    height = r1 - r0 + 1
    for size in range(120, 10, -1):   # the largest font whose ink is no taller than the published line
        font = ImageFont.load_default(size=size)
        l, t, r, b = font.getbbox(text, stroke_width=1)
        if b - t <= height:
            break
    im = Image.new("L", (r - l + 8, b - t + 8), 255)
    ImageDraw.Draw(im).text((4 - l, 4 - t), text, fill=0, font=font, stroke_width=1, stroke_fill=0)
    ink = np.asarray(im) < 128
    ys, xs = np.where(ink)
    ink = ink[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = ink.shape
    cx = (cols[0] + cols[-1]) // 2
    ox, oy = max(0, cx - w // 2), r1 + 1 - h
    canvas[oy:oy + h, ox:ox + w][ink] = 0
    return {"text": text, "published_line_box": published, "font_px": size}


def close_gaps(m, r):
    """Fill the gaps of dashed and dotted published lines, so a solid line can be scored against them."""
    if r <= 0:
        return m
    st = np.ones((2 * r + 1, 2 * r + 1), bool)
    return ndimage.binary_erosion(ndimage.binary_dilation(m, st), st, border_value=0) | m


def score(pubs, ours, region):
    """Two-way share within TOL px, pooled over colours. pubs = (raw, closed): published pixels are
    counted from the raw mask; our pixels are matched against the mask with dash gaps closed, so a
    solid line drawn over a dashed published line is not penalized for the gaps."""
    raw, closed = pubs
    pn = on = pt = ot = 0
    for k in raw:
        P = raw[k]
        O = ours.get(k, np.zeros_like(P)) & region
        if P.sum() == 0 and O.sum() == 0:
            continue
        dO = ndimage.distance_transform_edt(~O) if O.any() else np.full(P.shape, 1e9)
        dP = ndimage.distance_transform_edt(~closed[k]) if closed[k].any() else np.full(P.shape, 1e9)
        pn += int((dO[P] <= TOL).sum()); pt += int(P.sum())
        on += int((dP[O] <= TOL).sum()); ot += int(O.sum())
    return (pn / pt if pt else 0.0), (on / ot if ot else 0.0)


def transform(rows, kind, how, p_scale=1.0):
    out = []
    for r in rows:
        r = dict(r)
        if kind == "km":
            if how == "x0.95":
                r["surv"] = float(r["surv"]) * 0.95
            elif how == "x1.05":
                r["surv"] = min(1.0, float(r["surv"]) * 1.05)
            elif how.startswith("shift"):
                r["time"] = max(0.0, float(r["time"]) + float(how[5:]) / p_scale)
        else:
            if how == "x0.95":
                r["tpr"] = float(r["tpr"]) * 0.95
            elif how == "x1.05":
                r["tpr"] = min(1.0, float(r["tpr"]) * 1.05)
            elif how.startswith("shift"):
                r["fpr"] = max(0.0, min(1.0, float(r["fpr"]) + float(how[5:])))
        out.append(r)
    return out


def main():
    cfg_path, curves, pubdir, outdir = map(Path, sys.argv[1:5])
    outdir.mkdir(parents=True, exist_ok=True)
    cfg = json.load(open(cfg_path))
    results = {}
    canvases = {}
    cache = {}

    def models():
        if "m" not in cache:
            cache["m"] = json.load(open(curves.parent / "models.json"))
        return cache["m"]
    for pid, p in cfg["panels"].items():
        fig = p["figure"]
        if fig not in canvases:
            rgb = np.asarray(Image.open(pubdir / f"figure-{fig}.png").convert("RGB"))
            canvases[fig] = {"rgb": rgb, "ours": rgb.copy(), "pub_ink": np.zeros(rgb.shape[:2], bool),
                             "our_ink": np.zeros(rgb.shape[:2], bool), "insets": [], "titles": []}
        cv = canvases[fig]
        full = cv["rgb"]
        fgrey = np.asarray(Image.fromarray(full).convert("L")).astype(int)
        ax, ay = calibrate(fgrey, p["box"], p["xticks"], p["yticks"], p.get("xtick_skip", ()))
        for name, fit in (("x", ax), ("y", ay)):
            if fit[2] > TOL:
                raise SystemExit(f"{pid}: the {name} tick fit leaves a tick {fit[2]:.2f} px off the line, "
                                 f"above the {TOL} px the panel is scored at")
        # work in a window around the panel: coordinates relative to (wx, wy)
        M = 40
        wx, wy = max(0, p["box"][0] - M), max(0, p["box"][2] - M)
        wx1, wy1 = min(full.shape[1], p["box"][1] + M), min(full.shape[0], p["box"][3] + M)
        rgb = full[wy:wy1, wx:wx1]
        grey = fgrey[wy:wy1, wx:wx1]
        box = [p["box"][0] - wx, p["box"][1] - wx, p["box"][2] - wy, p["box"][3] - wy]
        skipped_ticks = ax[3]
        ax = (ax[0], ax[1] - wx, ax[2])
        ay = (ay[0], ay[1] - wy, ay[2])
        sat = rgb.astype(int).max(2) - rgb.astype(int).min(2)
        masks = [(m[0] - wx, m[1] - wx, m[2] - wy, m[3] - wy) for m in p.get("mask", [])]
        colours = {k: tuple(v) for k, v in p["colours"].items()}
        by_colour, region = series_masks(rgb, grey, box, colours, masks)
        # keys: one per published curve. "colour" when the panel has one curve of each colour,
        # "colour/style" when it has several, told apart by line type.
        types = p.get("linetypes")
        key = lambda s_: f"{s_['colour']}/{s_['style']}" if types else s_["colour"]
        key_colour = {}
        pub, specks = {}, np.zeros(rgb.shape[:2], bool)
        if types:
            for c, m in by_colour.items():
                parts = split_linetypes(m, types)
                specks |= parts.pop("specks")
                for style, mm in parts.items():
                    pub[f"{c}/{style}"] = mm
                    key_colour[f"{c}/{style}"] = colours[c]
            used = {key(s_) for s_ in p["series"]}
            pub = {k: v for k, v in pub.items() if k in used or v.any()}
        else:
            pub = dict(by_colour)
            key_colour = dict(colours)
        closing = p.get("close", 0)
        close_of = lambda k: (p.get("close_by_style", {}).get(k.split("/")[-1], closing) if types else closing)
        pub_closed = {k: close_gaps(v, close_of(k)) & region for k, v in pub.items()}
        width, mark = p.get("width", 5), p.get("mark", 14)

        def paths_of(s_, how=None):
            rows = read_curves(curves / s_["file"])
            if how:
                rows = transform(rows, p["kind"], how, p.get("time_scale", 1))
            if s_.get("group"):
                rows = [r for r in rows if r["group"] == s_["group"]]
            return (km_paths(rows, ax, ay, p.get("time_scale", 1)) if p["kind"] == "km"
                    else roc_paths(rows, ax, ay))

        def render(series_files, how=None, marks=True):
            """Our curves as solid lines, one mask per published curve (the masks that are scored)."""
            out = {k: np.zeros(rgb.shape[:2], bool) for k in pub}
            for s_ in series_files:
                out.setdefault(key(s_), np.zeros(rgb.shape[:2], bool))
                paths = paths_of(s_, how).values()
                if not marks:
                    paths = [(pts, []) for pts, _ in paths]
                out[key(s_)] |= draw(rgb.shape, paths, width, mark)
            return {k: v & region for k, v in out.items()}

        ours = render(p["series"])
        pn, on = score((pub, pub_closed), ours, region)
        controls, skipped = [], []

        def control(name, kind, masks_):
            if all(np.array_equal(masks_[k], ours[k]) for k in ours):
                skipped.append({"name": name, "kind": kind, "why": "its curves are pixel for pixel ours"})
                return
            cpn, con = score((pub, pub_closed), masks_, region)
            controls.append({"name": name, "kind": kind, "score": round(min(cpn, con), 4)})

        for c in p.get("wrong_input", []):
            control(c["name"], "wrong_input", render(c["series"]))
        xr = (p["xticks"][-1] - p["xticks"][0])
        what = "survival" if p["kind"] == "km" else "TPR"
        for how, name in (("x0.95", f"{what} x0.95"), ("x1.05", f"{what} x1.05"),
                          (f"shift{0.01 * xr * 1.08}", "shift 1% of the x axis"),
                          (f"shift{-0.01 * xr * 1.08}", "shift -1% of the x axis")):
            control(name, "near_miss", render(p["series"], how))
        for c in p.get("near_miss", []):
            control(c["name"], "near_miss", render(c["series"]))
        best = max(c["score"] for c in controls)
        thr = round(max(0.9, best + 0.005), 4)
        results[pid] = {"figure": fig, "pixels": {
            "tolerance_px": TOL, "dpi": 600, "published_near_ours": round(pn, 4), "ours_near_published": round(on, 4),
            "threshold": thr, "controls": controls},
            "calibration": {"x_residual_px": round(ax[2], 2), "y_residual_px": round(ay[2], 2)},
            "masked_boxes": [list(map(int, m)) for m in p.get("mask", [])],
            "published_pixels": {k: int(v.sum()) for k, v in pub.items()},
            "our_pixels": {k: int(v.sum()) for k, v in ours.items()}}
        if p["kind"] == "km":
            results[pid]["without_censor_marks"] = round(min(score((pub, pub_closed), render(p["series"], marks=False), region)), 4)
        if skipped_ticks:
            results[pid]["calibration"]["x_ticks_left_out"] = skipped_ticks
        if skipped:
            results[pid]["skipped_controls"] = skipped
        if types:
            results[pid]["specks_px"] = int(specks.sum())
        # render: erase every published curve with its antialiased edge, then draw ours in the
        # published colours and line types
        ink = specks.copy()
        for v in pub.values():
            ink |= v
        black = np.zeros(rgb.shape[:2], bool)
        for c, m in by_colour.items():
            if is_black(colours[c]):
                black |= m
        erase = ndimage.binary_dilation(ink, iterations=2) & region
        erase |= ndimage.binary_dilation(ink & ~black, iterations=6) & region & (sat > 12)
        erase |= ndimage.binary_dilation(black, iterations=4) & region & (grey < 250)
        # a published curve that runs on into a masked box (over the legend's corner) goes too:
        # the coloured ink there that is connected to a curve outside the box. Legend keys and
        # inset bars are pieces of their own and stay (the legend's outline, drawn over the curve,
        # cuts it, so pieces within 8 px of a curve count as joined to it).
        whole, inside = series_masks(rgb, grey, box, colours, [])
        every = np.zeros(rgb.shape[:2], bool)
        for c, m in whole.items():
            if not is_black(colours[c]):
                every |= m
        lab, _ = ndimage.label(every, structure=np.ones((3, 3), int))
        joined = np.isin(lab, np.unique(lab[ndimage.binary_dilation(ink, iterations=8) & every])) & every & ~region
        erase |= ndimage.binary_dilation(joined, iterations=2) & inside & ~region & (sat > 12)
        win = (slice(wy, wy1), slice(wx, wx1))
        cv["ours"][win][erase] = 255
        dashes = p.get("dash", {})
        for s_ in p["series"]:
            if types:
                m = np.zeros(rgb.shape[:2], bool)
                for pts, _ in paths_of(s_).values():
                    m |= draw_styled(rgb.shape, pts, width, dashes.get(s_["style"]))
                m &= region
            else:
                m = draw(rgb.shape, paths_of(s_).values(), width, mark) & region
            cv["ours"][win][m] = key_colour[key(s_)]
        for k, m in ours.items():
            cv["our_ink"][win] |= m
        for k, v in pub_closed.items():
            cv["pub_ink"][win] |= v if types else pub[k]
        if "inset" in p:
            cv["insets"].append((pid, p["inset"]))
        if "title_p" in p:
            cv["titles"].append((pid, p["box"], p["title_p"]))
    for fig, cv in canvases.items():
        grey = np.asarray(Image.fromarray(cv["rgb"]).convert("L")).astype(int)
        for pid, inset in cv["insets"]:
            results[pid]["inset_bars"] = redraw_inset(cv["ours"], grey, inset, curves)
        for pid, box, path in cv["titles"]:
            results[pid]["title_p"] = retitle(cv["ours"], grey, box, model_value(models(), path))
        Image.fromarray(cv["ours"]).save(outdir / f"fig{fig}_ours.png", optimize=True)
        base = np.where(grey < 200, 200, 255).astype(np.uint8)
        ov = np.stack([base, base, base], -1)
        P, O = cv["pub_ink"], cv["our_ink"]
        ov[P & ~O] = (0, 190, 210)
        ov[O & ~P] = (220, 30, 30)
        ov[P & O] = (0, 0, 0)
        for pid, inset in cv["insets"]:   # our bars: their outline over the published bars
            for bar, o in zip(inset["bars"], results[pid]["inset_bars"]):
                x0, x1, yt, base = o.pop("_rect")
                for t in range(4):
                    ov[yt + t, x0:x1 + 1] = ov[base - t, x0:x1 + 1] = (220, 30, 30)
                    ov[yt:base + 1, x0 + t] = ov[yt:base + 1, x1 - t] = (220, 30, 30)
        Image.fromarray(ov).save(outdir / f"fig{fig}_overlay.png", optimize=True)
    (outdir / "pixel_scores.json").write_text(json.dumps(results, indent=1) + "\n")
    for k, v in results.items():
        print(k, v["pixels"]["published_near_ours"], v["pixels"]["ours_near_published"],
              [c["score"] for c in v["pixels"]["controls"]])


if __name__ == "__main__":
    main()
