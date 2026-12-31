"""Draw our Figs 2-6 and Additional file 1's Figs S1-S32 on the published frames, overlay and score them.

    python figures.py PUBLISHED_DIR CALIBRATION.json ROC.json DENSITIES.json OUT_DIR [--supplement S1.DOC]
                      [NAME=ROC.json | roc_NAME.json ...]

NAME=ROC.json adds Figs 2-5 for another network (genetic.py), drawn and scored the same way.

Figs 2-6: a copy of the published JPEG with its coloured traces removed and ours drawn in the
published colours and styles (fig*_ours.png); an overlay with the published figure in the red channel
and ours in green and blue (fig*_overlay.png: cyan is ink only in the paper, red only in ours, black
both). Figs S1-S32 are vector drawings in the Word file: the published frame is the drawing itself,
rendered at its own pixel size (supp.py reads its axes, ticks and curves as numbers).

Scores, both ways, on the trace pixels inside the axes box: the share of published trace pixels within
2 px of our trace of the same colour, and of ours within 2 px of the published. The smaller is the
score. Legends and text are masked. In Figs 2-5 the markers are masked too: the published markers sit
at the authors' thresholds and ours at our own, so only the lines are scored (the zones around the
published markers are left out both ways; our markers are drawn in the picture, not in the scored
mask). Known-wrong variants are scored with the same code: wrong inputs (the other curve, a random
predictor, our curves of the other training sizes and of the other networks, the binary network, the
average instead of the difference) and near misses (TPR shifted by 0.03, density x 0.95 and x 1.05,
x shifted by 1% of the axis, classes swapped). The pass mark is 0.90, or just above the best control
when a control reaches it.

Fig. 6 and Figs S1-S32 also get, as wrong inputs, a curve that holds no data (no density, a uniform
density across the axis; for a CDF, the uniform CDF across the axis) and, in Figs S1-S32, our series of
each of the 15 other combinations of network, statistic and property, stretched onto the panel's x axis
(the range from its smallest SGI value to the 99th percentile of its SGI pairs mapped onto the axis).
A control that draws nothing inside the box, or draws exactly what ours draws (a swap or a scaling of
a curve that lies on the baseline), cannot tell anything and is listed apart ("controls_left_out").

Every picture of ours is our series on the published picture ("layout": drawn_on_published). Our
values that fall outside a published axis are counted ("off_axis"), not moved: the share of our pairs
more than one pixel left or right of the box comes from ks_tests.py, counted on the pairs. The KSStat
and P-value printed inside a published density panel are the paper's; on the picture of ours they are
replaced by our own (the overlay keeps the paper's in its published layer).

Writes OUT_DIR/figures/*.png and OUT_DIR/comparison.json.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from PIL import ImageFont
from scipy.ndimage import binary_dilation, distance_transform_edt, label

TOL = 2.0
BASE_MARK = 0.90
BLUE = (0, 0, 255)
RED = (255, 0, 0)


def colour_masks(a: np.ndarray):
    r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    blue = (b > 140) & (r < 140) & (g < 140) & (b - r > 60)
    red = (r > 140) & (g < 140) & (b < 140) & (r - b > 60)
    return {"blue": blue, "red": red}


def inside(shape, box, masks_px=()):
    m = np.zeros(shape[:2], dtype=bool)
    l, t, r, b = box
    m[t + 2:b - 1, l + 2:r - 1] = True
    for (x0, y0, x1, y1) in masks_px:
        m[int(y0):int(y1) + 1, int(x0):int(x1) + 1] = False
    return m


ERASE_MARGIN = 5  # the half-size of the published markers, which reach this far outside the box at (0, 0) and (1, 1)


def erase_region(shape, box, keep=()):
    """Where published traces are removed: the axes box and 5 px around it, except kept areas."""
    m = np.zeros(shape[:2], dtype=bool)
    l, t, r, b = box
    m[max(t - ERASE_MARGIN, 0):b + ERASE_MARGIN + 1, max(l - ERASE_MARGIN, 0):r + ERASE_MARGIN + 1] = True
    for (x0, y0, x1, y1) in keep:
        m[int(y0):int(y1) + 1, int(x0):int(x1) + 1] = False
    return m


def erase_traces(a: np.ndarray, region: np.ndarray, interior: np.ndarray | None = None) -> np.ndarray:
    """White out every coloured pixel (the traces and their anti-aliased fringe) and the light-grey JPEG
    residue around them in the region; black and dark-grey ink (axes, diagonal) stays."""
    out = a.copy()
    chroma = a.max(axis=2).astype(int) - a.min(axis=2).astype(int)
    light = a.astype(int).mean(axis=2) > 190
    interior = region if interior is None else interior
    out[region & (chroma > 30)] = 255
    out[interior & ((chroma > 6) | light)] = 255
    return out


def marker_zones(pub: np.ndarray, region: np.ndarray) -> np.ndarray:
    """Where the published figure draws a marker: every small white area fully enclosed by coloured
    ink (the inside of a triangle or square outline, 60 px or less), grown by 4 px to cover the outline."""
    a = pub.astype(int)
    coloured = (a.max(axis=2) - a.min(axis=2)) > 40
    lab, n = label(~coloured & region)
    if n == 0:
        return np.zeros(region.shape, dtype=bool)
    sizes = np.bincount(lab.ravel())
    edge = binary_dilation(~region, iterations=1)  # an area that touches the edge of the region is not enclosed
    open_ = np.unique(lab[edge & (lab > 0)])
    small = np.zeros(n + 1, dtype=bool)
    small[1:] = sizes[1:] <= 60
    small[open_] = False
    return binary_dilation(small[lab], iterations=4)


def clip_segment(p, q, box):
    """Liang-Barsky: the part (ta, tb) of segment p-q inside box (x0, y0, x1, y1), or None."""
    (x0, y0), (x1, y1) = p, q
    dx, dy = x1 - x0, y1 - y0
    ta, tb = 0.0, 1.0
    for d, lo, hi in ((dx, box[0] - x0, box[2] - x0), (dy, box[1] - y0, box[3] - y0)):
        if d == 0:
            if lo > 0 or hi < 0:
                return None
            continue
        t0, t1 = lo / d, hi / d
        if t0 > t1:
            t0, t1 = t1, t0
        ta, tb = max(ta, t0), min(tb, t1)
        if ta > tb:
            return None
    return ta, tb


def dashed(draw, pts, fill, width, on=6.0, off=4.0, box=None):
    """A dashed polyline. Only the part of each segment inside box is drawn; the dash phase runs on
    along the whole line, so a curve that leaves the picture costs nothing and keeps its pattern."""
    period, phase = on + off, 0.0
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        seg = float(np.hypot(x1 - x0, y1 - y0))
        if not np.isfinite(seg) or seg == 0:
            continue
        part = clip_segment((x0, y0), (x1, y1), box) if box else (0.0, 1.0)
        if part:
            t, end = part[0] * seg, part[1] * seg
            while t < end - 1e-9:
                pos = (phase + t) % period
                step = min((on - pos) if pos < on else (period - pos), end - t)
                step = max(step, 1e-6)
                if pos < on:
                    a, b = t / seg, (t + step) / seg
                    draw.line([(x0 + a * (x1 - x0), y0 + a * (y1 - y0)), (x0 + b * (x1 - x0), y0 + b * (y1 - y0))],
                              fill=fill, width=width)
                t += step
        phase = (phase + seg) % period


def solid(draw, pts, fill, width, box):
    """A solid polyline, each segment clipped to box first (PIL is slow and imprecise far off the picture)."""
    for p, q in zip(pts[:-1], pts[1:]):
        if not (np.isfinite(p[0]) and np.isfinite(p[1]) and np.isfinite(q[0]) and np.isfinite(q[1])):
            continue
        part = clip_segment(p, q, box)
        if part:
            a, b = part
            draw.line([(p[0] + a * (q[0] - p[0]), p[1] + a * (q[1] - p[1])), (p[0] + b * (q[0] - p[0]), p[1] + b * (q[1] - p[1]))],
                      fill=fill, width=width)


def trace_layer(size, pts, colour, style, width, marker=None, marker_pts=None, line=True):
    """One trace on its own transparent layer (the line, its markers, or both); returns the layer."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fill = colour + (255,)
    pts = [(float(x), float(y)) for x, y in pts]
    box = (-20.0, -20.0, size[0] + 20.0, size[1] + 20.0)
    if not line:
        pass
    elif style == "dashed":
        dashed(d, pts, fill, width, box=box)
    else:
        solid(d, pts, fill, width, box)
    for (x, y) in marker_pts or []:
        if marker == "triangle":
            d.polygon([(x, y - 4), (x - 4, y + 3), (x + 4, y + 3)], outline=fill)
        elif marker == "square":
            d.rectangle([x - 3, y - 3, x + 3, y + 3], outline=fill)
    return layer


def score(pub: dict, ours: dict, region: np.ndarray, colours=("blue", "red")):
    """Both-way shares within TOL px over the colours present (or over the colours named)."""
    hit_p = tot_p = hit_o = tot_o = 0
    for c in colours:
        p = pub[c] & region
        o = ours[c] & region
        if not p.any() or not o.any():
            tot_p += int(p.sum())
            tot_o += int(o.sum())
            continue
        dist_to_o = distance_transform_edt(~o)
        dist_to_p = distance_transform_edt(~p)
        hit_p += int((dist_to_o[p] <= TOL).sum())
        tot_p += int(p.sum())
        hit_o += int((dist_to_p[o] <= TOL).sum())
        tot_o += int(o.sum())
    a = hit_p / tot_p if tot_p else 0.0
    b = hit_o / tot_o if tot_o else 0.0
    return round(a, 4), round(b, 4)


def compose(base: np.ndarray, layers, region: np.ndarray):
    img = Image.fromarray(base).convert("RGBA")
    masks = {}
    for name, layer in layers:
        arr = np.asarray(layer)
        m = (arr[..., 3] > 0) & region
        masks[name] = m
        clipped = arr.copy()
        clipped[~region] = 0
        img = Image.alpha_composite(img, Image.fromarray(clipped))
    return np.asarray(img.convert("RGB")), masks


def overlay(pub: np.ndarray, ours: np.ndarray) -> np.ndarray:
    lp = np.asarray(Image.fromarray(pub).convert("L"))
    lo = np.asarray(Image.fromarray(ours).convert("L"))
    return np.stack([lp, lo, lo], axis=2)


def mark(controls):
    best = max([c["score"] for c in controls], default=0.0)
    return round(max(BASE_MARK, best + 0.01), 4)


def usable(m: dict, ours: dict, kind: str):
    """Why a control cannot be used, or None: it draws nothing inside the scored region, or (a near
    miss) it draws exactly the pixels ours draws."""
    if not any(v.any() for v in m.values()):
        return "draws nothing inside the box"
    if kind == "near_miss" and all(np.array_equal(m[c], ours[c]) for c in ours):
        return "draws exactly what ours draws"
    return None


def kde(sample, bw, grid):
    """Gaussian kernel density of a sample on a grid."""
    z = (np.asarray(grid)[:, None] - np.asarray(sample)[None, :]) / bw
    return np.exp(-0.5 * z * z).sum(axis=1) / (len(sample) * bw * np.sqrt(2 * np.pi))


# ---------------------------------------------------------------- ROC figures (Figs 2-5)

ROC_FIGS = {
    "fig2": ("figure-2.jpg", "unlabelled20/ssl/weighted", "unlabelled20/svm/weighted", "square"),
    "fig3": ("figure-3.jpg", "unlabelled50/ssl/weighted", "unlabelled50/svm/weighted", "square"),
    "fig4": ("figure-4.jpg", "unlabelled80/ssl/weighted", "unlabelled80/svm/weighted", "square"),
    "fig5": ("figure-5.jpg", "unlabelled50/ssl/weighted", "unlabelled50/ssl/binary", "square"),
}
NETWORK_LABELS = {"methods": "the network the Methods describe",
                  "genetic_other": "the network with other papers' genetic interactions",
                  "genetic_other_no_tong_pairs": "the network with other papers' genetic interactions, Tong pairs removed"}
SIZE_LABELS = {"unlabelled20": "20% unlabelled", "unlabelled50": "50% unlabelled", "unlabelled80": "80% unlabelled"}


def roc_figure(pub_dir, cal, rocs, net, out_dir, fig_id, suffix=""):
    """rocs: {network name: its roc.json}; net: the network drawn. The other networks and the other
    training sizes are wrong-input controls."""
    roc = rocs[net]
    fname, blue_key, red_key, red_marker = ROC_FIGS[fig_id]
    pub = np.asarray(Image.open(pub_dir / fname).convert("RGB"))
    l, t, r, b = cal["roc"]["box"][fname]

    def px(points):
        return [(l + x * (r - l), b - y * (b - t)) for x, y in points]

    lx0, ly0, lx1, ly1 = cal["roc"]["legend_mask_data"]
    legend = (l + lx0 * (r - l) - 2, b - ly1 * (b - t), r, b)
    box_region = inside(pub.shape, (l, t, r, b), [legend])
    zones = marker_zones(pub, box_region)
    region = box_region & ~zones  # the lines only: the published markers and what lies under them are left out
    base = erase_traces(pub, erase_region(pub.shape, (l, t, r, b), [legend]), box_region)
    # the eraser also takes the anti-aliased "Random" diagonal where the traces cross it: draw it again
    canvas = Image.fromarray(base)
    ImageDraw.Draw(canvas).line(px([(0, 0), (1, 1)]), fill=(0, 0, 0), width=1)
    keep = np.asarray(canvas)
    lm = np.zeros(pub.shape[:2], dtype=bool)
    lm[int(legend[1]):int(legend[3]) + 1, int(legend[0]):int(legend[2]) + 1] = True
    base = np.where(lm[..., None], base, keep)
    pmask = colour_masks(pub)
    size = (pub.shape[1], pub.shape[0])

    def render(blue_pts, red_pts):
        """The picture (lines and markers) and the scored masks (lines only)."""
        lines = [("blue", trace_layer(size, px(blue_pts), BLUE, "solid", 1)),
                 ("red", trace_layer(size, px(red_pts), RED, "dashed", 1))]
        marks = [("blue_markers", trace_layer(size, px(blue_pts), BLUE, "solid", 1, "triangle", px(blue_pts), line=False)),
                 ("red_markers", trace_layer(size, px(red_pts), RED, "dashed", 1, red_marker, px(red_pts), line=False))]
        img, _ = compose(base, lines + marks, box_region)
        _, masks = compose(base, lines, region)
        return img, masks

    blue_pts = roc["curves"][blue_key]["points"]
    red_pts = roc["curves"][red_key]["points"]
    img, om = render(blue_pts, red_pts)
    s_pub, s_ours = score(pmask, om, region)
    per_curve = {c: min(score(pmask, om, region, (c,))) for c in ("blue", "red")}

    def shifted(pts, dy):
        return [[x, float(np.clip(y + dy, 0, 1))] if 0 < i < len(pts) - 1 else [x, y] for i, (x, y) in enumerate(pts)]

    diag = [[q, q] for q in np.linspace(0, 1, 26)]
    variants = [("curves swapped", "wrong_input", red_pts, blue_pts),
                ("random predictor (both curves on the diagonal)", "wrong_input", diag, diag)]
    # really different inputs: our curves of every other training size and network
    c = roc["curves"]
    if fig_id == "fig5":
        variants.append(("our Fig. 3 curves (SSL and SVM, weighted network) in place of weighted and binary", "wrong_input",
                         c["unlabelled50/ssl/weighted"]["points"], c["unlabelled50/svm/weighted"]["points"]))
        variants.append(("our SSL curves at 20% and 80% unlabelled in place of weighted and binary", "wrong_input",
                         c["unlabelled20/ssl/weighted"]["points"], c["unlabelled80/ssl/weighted"]["points"]))
        for other, oroc in rocs.items():
            if other != net:
                variants.append((f"the same curves on {NETWORK_LABELS.get(other, other)}", "wrong_input",
                                 oroc["curves"][blue_key]["points"], oroc["curves"][red_key]["points"]))
    else:
        mine = blue_key.split("/")[0]
        for other, oroc in rocs.items():
            for size_ in SIZE_LABELS:
                if (other, size_) != (net, mine):
                    where = "" if other == net else f" on {NETWORK_LABELS.get(other, other)}"
                    variants.append((f"our curves at {SIZE_LABELS[size_]}{where}", "wrong_input",
                                     oroc["curves"][blue_key.replace(mine, size_)]["points"],
                                     oroc["curves"][red_key.replace(mine, size_)]["points"]))
    variants += [("TPR + 0.03", "near_miss", shifted(blue_pts, 0.03), shifted(red_pts, 0.03)),
                 ("TPR - 0.03", "near_miss", shifted(blue_pts, -0.03), shifted(red_pts, -0.03))]
    controls = []
    for name, kind, bp, rp in variants:
        _, m = render(bp, rp)
        controls.append({"name": name, "kind": kind, "score": min(score(pmask, m, region))})
    Image.fromarray(img).save(out_dir / f"{fig_id}{suffix}_ours.png")
    Image.fromarray(overlay(pub, img)).save(out_dir / f"{fig_id}{suffix}_overlay.png")
    # area under each published curve, read from the figure: the top-most trace pixel of the colour in
    # each pixel column of the box (legend masked), linearly filled across empty columns
    pub_auc, pub_tpr = {}, {}
    for c in ("blue", "red"):
        m = pmask[c] & box_region
        xs, ys = [], []
        for col in range(l + 1, r):
            rows = np.where(m[:, col])[0]
            if len(rows):
                xs.append((col - l) / (r - l))
                ys.append((b - rows.min()) / (b - t))
        xs, ys = np.r_[0.0, xs, 1.0], np.r_[0.0, ys, 1.0]
        pub_auc[c] = round(float(np.trapezoid(np.maximum.accumulate(ys), xs)), 3)
        pub_tpr[c] = {f"{x:g}": round(float(np.interp(x, xs, np.maximum.accumulate(ys))), 2) for x in (0.02, 0.05, 0.09, 0.2, 0.5)}
    return {"tolerance_px": TOL, "published_near_ours": s_pub, "ours_near_published": s_ours,
            "threshold": mark(controls), "controls": controls, "published_auc_read": pub_auc,
            "published_tpr_read": pub_tpr,
            "ours_auc": {"blue": roc["curves"][blue_key]["auc_mean"], "red": roc["curves"][red_key]["auc_mean"]},
            "ours_auc_repeats": {"blue": roc["curves"][blue_key]["auc_repeats"], "red": roc["curves"][red_key]["auc_repeats"]},
            "ours_tpr_at_0.09": {"blue": roc["curves"][blue_key]["tpr_at_fpr_mean"][9],
                                 "red": roc["curves"][red_key]["tpr_at_fpr_mean"][9]},
            "curves": {"blue": blue_key, "red": red_key}, "size": [pub.shape[1], pub.shape[0]],
            "published_marker_zone_px": int(zones.sum()), "scored": "lines only; markers masked",
            "per_curve": per_curve,
            "layout": {"drawn_on_published": True}}


# ---------------------------------------------------------------- densities: what falls outside an axis

def beyond(e, panel, c):
    """The share of our pairs of class c more than one pixel left and right of the panel's box (ks_tests.py)."""
    b = e["beyond_axis"][panel][c]
    return {"share_of_pairs_left_of_x_axis": round(b["left"], 4), "share_of_pairs_right_of_x_axis": round(b["right"], 4),
            "share_of_pairs_beyond_x_axis": round(b["left"] + b["right"], 4), "pairs": b["pairs"]}


def off_axis(e, xlim, ylim, on, units=1.0, panel=None):
    """Per class: how much of ours lies outside the published axes. xlim, ylim in published units."""
    out = {}
    for c in ("sgi", "nonsgi"):
        gx = np.array(e[c]["x"]) * units
        gy = np.array(e[c]["y"]) / units
        out[c] = {
            "default_grid_points_outside": int(((gx < xlim[0]) | (gx > xlim[1]) | (gy > ylim[1])).sum()),
            "default_grid_points": int(len(gx)),
            **beyond(e, panel, c),
            "drawn_points_above_y_axis": int((np.array(on[c]) > ylim[1]).sum()),
            "drawn_points": int(len(on[c])),
            "peak_ours": float(f"{max(float(np.max(on[c])), float(gy.max())):.4g}"), "y_axis_end": float(f"{ylim[1]:.4g}"),
        }
    return out


# ---------------------------------------------------------------- Fig. 6

def fig6(pub_dir, cal, dens, out_dir):
    c6 = cal["fig6"]
    pub = np.asarray(Image.open(pub_dir / c6["figure"]).convert("RGB"))
    size = (pub.shape[1], pub.shape[0])
    pmask = colour_masks(pub)
    tx0, ty0, tx1, ty1 = c6["text_mask_box_fraction"]
    regions, mappers, limits = {}, {}, {}
    full_region = np.zeros(pub.shape[:2], dtype=bool)
    erase = np.zeros(pub.shape[:2], dtype=bool)
    for k, p in c6["panels"].items():
        l, t, r, b = p["box"]
        text = (l + tx0 * (r - l), t + ty0 * (b - t), l + tx1 * (r - l), t + ty1 * (b - t))
        regions[k] = inside(pub.shape, p["box"], [text])
        full_region |= regions[k]
        erase |= erase_region(pub.shape, p["box"], [text])
        (vx0, px0), (vx1, px1) = p["x"]
        (vy0, py0), (vy1, py1) = p["y"]
        mappers[k] = (lambda x, y, px0=px0, px1=px1, vx0=vx0, vx1=vx1, py0=py0, py1=py1, vy0=vy0, vy1=vy1:
                      (px0 + (np.asarray(x) - vx0) * (px1 - px0) / (vx1 - vx0),
                       py0 + (np.asarray(y) - vy0) * (py1 - py0) / (vy1 - vy0)))
        limits[k] = ((vx0 + (l - px0) * (vx1 - vx0) / (px1 - px0), vx0 + (r - px0) * (vx1 - vx0) / (px1 - px0)),
                     (vy0 + (b - py0) * (vy1 - vy0) / (py1 - py0), vy0 + (t - py0) * (vy1 - vy0) / (py1 - py0)))
    base = erase_traces(pub, erase, full_region)

    def layers_for(k, sgi, non):
        mp = mappers[k]
        xs, ys = mp(sgi[0], sgi[1])
        xn, yn = mp(non[0], non[1])
        return [("blue", trace_layer(size, list(zip(xs, ys)), BLUE, "solid", 2)),
                ("red", trace_layer(size, list(zip(xn, yn)), RED, "dashed", 2))]

    def curves(key, amp=1.0, dx=0.0):
        e = dens[key]
        return ((np.array(e["sgi"]["x"]) + dx, np.array(e["sgi"]["y"]) * amp),
                (np.array(e["nonsgi"]["x"]) + dx, np.array(e["nonsgi"]["y"]) * amp))

    def on_axis(key, k, amp=1.0, dx=0.0):
        """Our density on 512 points across the published x axis of panel k (ks_tests.py)."""
        o = dens[key]["on_axis"][f"fig6.{k}"]
        x = np.linspace(o["x"][0], o["x"][1], len(o["sgi"])) + dx
        return (x, np.array(o["sgi"]) * amp), (x, np.array(o["nonsgi"]) * amp)

    img, result = Image.fromarray(base).convert("RGBA"), {}
    for k, p in c6["panels"].items():
        key = f"weighted/diff_{p['property']}"
        sgi, non = on_axis(key, k)
        lay = layers_for(k, sgi, non)
        # each panel's curves are clipped to that panel: a curve that leaves its box is not drawn in another
        panel_img, om = compose(np.asarray(img.convert("RGB")), lay, regions[k])
        img = Image.fromarray(panel_img).convert("RGBA")
        s_pub, s_ours = score(pmask, om, regions[k])
        span = p["x"][1][0] - p["x"][0][0]
        controls, left_out = [], []
        gx = np.linspace(limits[k][0][0], limits[k][0][1], 512)
        flat = lambda v: ((gx, np.full(512, v)), (gx, np.full(512, v)))
        for name, kind, (cs, cn) in (
            ("no density (a flat line at zero)", "wrong_input", flat(0.0)),
            ("a uniform density across the axis", "wrong_input", flat(1.0 / (gx[-1] - gx[0]))),
            ("binary network, same property", "wrong_input", curves(f"binary/diff_{p['property']}")),
            ("average instead of absolute difference, weighted network", "wrong_input", curves(f"weighted/avg_{p['property']}")),
            ("average instead of absolute difference, binary network", "wrong_input", curves(f"binary/avg_{p['property']}")),
            ("classes swapped", "near_miss", (non, sgi)),
            ("density x 1.05", "near_miss", on_axis(key, k, amp=1.05)),
            ("density x 0.95", "near_miss", on_axis(key, k, amp=0.95)),
            ("x shifted by 1% of the axis", "near_miss", on_axis(key, k, dx=0.01 * span)),
        ):
            _, m = compose(base, layers_for(k, cs, cn), regions[k])
            why = usable(m, om, kind)
            if why:
                left_out.append({"name": name, "kind": kind, "why": why})
                continue
            controls.append({"name": name, "kind": kind, "score": min(score(pmask, m, regions[k]))})
        e = dens[key]
        o = dens[key]["on_axis"][f"fig6.{k}"]
        result[f"fig6.{k}"] = {"tolerance_px": TOL, "published_near_ours": s_pub, "ours_near_published": s_ours,
                               "threshold": mark(controls), "controls": controls, "controls_left_out": left_out, "density": key,
                               "labels_ours": {"D": f"{e['D']:.4f}", "P": f"{e['P']:.4e}"},
                               "axis_max_published": p["x"][1][0] if k != "a" else 460,
                               "sgi_99th_percentile_ours": float(np.percentile(np.array(e["ecdf_sgi"]), 99)),
                               "sgi_median_ours": float(np.median(np.array(e["ecdf_sgi"]))),
                               "off_axis": off_axis(e, limits[k][0], limits[k][1], o, panel=f"fig6.{k}"),
                               "layout": {"drawn_on_published": True}}
    out = np.asarray(img.convert("RGB"))
    # the picture of ours carries our KS statistic and P-value in place of the paper's label
    canvas = Image.fromarray(out)
    dr = ImageDraw.Draw(canvas)
    for k, p in c6["panels"].items():
        l, t, r, b = p["box"]
        x0, y0, y1 = l + tx0 * (r - l), t + ty0 * (b - t), t + ty1 * (b - t)
        dr.rectangle([x0, y0 + 2, r - 2, y1], fill=(255, 255, 255))
        lab = result[f"fig6.{k}"]["labels_ours"]
        dr.text((x0 + 4, y0 + 5), f"KSStat={lab['D']}", fill=(0, 0, 0), font=_font(9))
        dr.text((x0 + 4, y0 + 16), f"P-value={lab['P']}", fill=(0, 0, 0), font=_font(9))
    out = np.asarray(canvas)
    Image.fromarray(out).save(out_dir / "fig6_ours.png")
    Image.fromarray(overlay(pub, out)).save(out_dir / "fig6_overlay.png")
    return result


# ---------------------------------------------------------------- Additional file 1, Figs S1-S32

def _font(height):
    return ImageFont.load_default(size=max(int(round(height)), 8))


def render_drawing(f, curves=True, labels=None):
    """The published drawing at its own pixel size, from its vector records, in their order (the
    filled polygons are the white backgrounds of the axes and of the legend, so the legend covers what
    lies under it); without the two curves when curves is False (the frame ours is drawn on). labels
    {"D", "P"} replaces the KSStat and P-value printed in a density panel."""
    W, H = f["size"]
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    skip = {id(seg) for c in f["curves"].values() for seg in c["segments"]}
    for rec in sorted(f["lines"] + f.get("polygons", []), key=lambda q: q["order"]):
        if "colour" not in rec:
            d.polygon([(float(x), float(y)) for x, y in rec["pts"]], fill=(255, 255, 255))
            continue
        if not curves and id(rec["pts"]) in skip:
            continue
        d.line([(float(x), float(y)) for x, y in rec["pts"]], fill=tuple(rec["colour"]), width=int(rec["width"]))
    l, t, r, b = f["box"]
    for tx in f["texts"]:
        if not tx["text"].strip():
            continue
        if labels:
            m = re.match(r"\s*(KSStat|P-value)\s*=", tx["text"])
            if m:
                tx = {**tx, "text": f"{m.group(1)}={labels['D' if m.group(1) == 'KSStat' else 'P']}"}
        font = _font(tx["height"])
        if tx["x"] < l - 25 and len(tx["text"]) > 6:  # the y-axis title, written upwards
            x0, y0, x1, y1 = font.getbbox(tx["text"])
            tile = Image.new("RGB", (x1 + 4, y1 + 4), (255, 255, 255))
            ImageDraw.Draw(tile).text((2, 2), tx["text"], fill=(0, 0, 0), font=font)
            tile = tile.rotate(90, expand=True)
            img.paste(tile, (int(tx["x"] - tile.size[0] / 2), int(tx["y"] - tile.size[1] / 2)))
            continue
        # GDI text alignment: 6 centre, 2 right, else left; 24 baseline, else top
        anchor = ("m" if tx["align"] & 6 == 6 else "r" if tx["align"] & 2 else "l") + ("s" if tx["align"] & 24 == 24 else "a")
        d.text((float(tx["x"]), float(tx["y"])), tx["text"], fill=(0, 0, 0), font=font, anchor=anchor)
    return np.asarray(img)


def supplement(doc_path, dens, table, out_dir):
    """Figs S1-S32: our densities and empirical CDFs on the published drawings, scored like Fig. 6."""
    import supp
    figs = supp.figures(Path(doc_path).read_bytes())
    units = table["units"]
    qs = np.linspace(0, 1, 512)
    result, published = {}, {}
    for f in figs:
        k = f["number"]
        fid = f"figS{k}"
        key = f"{f['network']}/{f['stat']}_{f['property']}"
        e = dens[key]
        W, H = f["size"]
        l, t, r, b = f["box"]
        (ax, bx), (ay, by) = f["x"], f["y"]
        row = next(q for q in table["rows"] if q["id"] == f"{f['stat']}_{f['property']}")[f["network"]]
        ours_labels = {"D": f"{row['D']:.4f}", "P": f"{row['P']:.4e}"}
        pub = render_drawing(f)
        base = render_drawing(f, curves=False, labels=ours_labels if f["kind"] == "density" else None)
        # text and legend inside the box are masked
        masks_px = []
        for pg in f.get("polygons", [])[1:]:  # the legend's white box (the first polygon is the axes background)
            xs, ys = [q[0] for q in pg["pts"]], [q[1] for q in pg["pts"]]
            masks_px.append((min(xs) - 2, min(ys) - 2, max(xs) + 2, max(ys) + 2))
        for tx in f["texts"]:
            if tx["text"].strip() and l < tx["x"] < r and t < tx["y"] < b:
                w = _font(tx["height"]).getbbox(tx["text"])[2]
                x0 = tx["x"] - (w / 2 if tx["align"] & 6 == 6 else 0)
                top = tx["y"] - (tx["height"] + 3 if tx["align"] & 24 == 24 else 3)
                masks_px.append((x0 - (60 if f["kind"] == "ecdf" else 4), top, x0 + w + 8, top + tx["height"] + 8))
        region = inside((H, W), (int(round(l)), int(round(t)), int(round(r)), int(round(b))), masks_px)
        pmask = {}
        colour_of = {c: f["curves"][c]["colour"] for c in ("sgi", "nonsgi")}  # densities: SGI blue; CDFs: SGI red
        for c, name in colour_of.items():
            layer = Image.new("L", (W, H), 0)
            dr = ImageDraw.Draw(layer)
            for seg in f["curves"][c]["segments"]:
                dr.line([(float(x), float(y)) for x, y in seg], fill=255, width=int(f["curves"][c]["width"]))
            pmask[name] = np.asarray(layer) > 0
        width = int(f["curves"]["sgi"]["width"])
        red_style = "dashed" if f["kind"] == "density" else "solid"

        def to_px(x, y):
            return list(zip((np.asarray(x) - ax) / bx, (np.asarray(y) - ay) / by))

        def layers(sgi, non):
            rgb = {"blue": BLUE, "red": RED}
            return [(colour_of["sgi"], trace_layer((W, H), to_px(*sgi), rgb[colour_of["sgi"]], "solid", width)),
                    (colour_of["nonsgi"], trace_layer((W, H), to_px(*non), rgb[colour_of["nonsgi"]], red_style, width))]

        def series(key2, panel=None, amp=1.0, dx=0.0, xscale=1.0, convert=True):
            """Our two curves for a density key in published units: on the panel's own grid when it has
            one, else on R's default grid; the empirical CDF from 512 quantiles."""
            e2 = dens[key2]
            c = e2.get("units", 1.0) if convert else 1.0
            if f["kind"] == "ecdf":
                return ((np.array(e2["ecdf_sgi"]) * c * xscale + dx, qs), (np.array(e2["ecdf_nonsgi"]) * c * xscale + dx, qs))
            o = e2["on_axis"].get(panel) if panel else None
            if o and convert:
                x = np.linspace(o["x"][0], o["x"][1], len(o["sgi"])) + dx
                return (x, np.array(o["sgi"]) * amp), (x, np.array(o["nonsgi"]) * amp)
            return ((np.array(e2["sgi"]["x"]) * c + dx, np.array(e2["sgi"]["y"]) / c * amp),
                    (np.array(e2["nonsgi"]["x"]) * c + dx, np.array(e2["nonsgi"]["y"]) / c * amp))

        def stretched(key2):
            """Our two curves of another network, statistic or property on this panel's x axis: the range
            from its smallest SGI value to the 99th percentile of its SGI pairs is mapped onto the axis
            (both classes with the same map), so a wrong input lies inside the box whatever its units."""
            e2 = dens[key2]
            a, bq = np.array(e2["ecdf_sgi"]), np.array(e2["ecdf_nonsgi"])
            lo, hi = float(a[0]), float(np.percentile(a, 99))
            k2 = span / (hi - lo) if hi > lo else 1.0
            mp = lambda v: f["x_limits"][0] + (v - lo) * k2
            if f["kind"] == "ecdf":
                return (mp(a), qs), (mp(bq), qs)
            grid = np.linspace(f["x_limits"][0], f["x_limits"][1], 512)
            # the density of the mapped values, from the 512 quantiles and the bandwidth of the full sample
            return ((grid, kde(mp(a), e2["sgi"]["bw"] * k2, grid)), (grid, kde(mp(bq), e2["nonsgi"]["bw"] * k2, grid)))

        sgi, non = series(key, fid)
        img, om = compose(base, layers(sgi, non), region)
        s_pub, s_ours = score(pmask, om, region)
        span = f["x_limits"][1] - f["x_limits"][0]
        other_net = "weighted" if f["network"] == "binary" else "binary"
        other_stat = "diff" if f["stat"] == "avg" else "avg"
        gx = np.linspace(f["x_limits"][0], f["x_limits"][1], 512)
        flat = lambda v: ((gx, np.full(512, v)), (gx, np.full(512, v)))
        if f["kind"] == "density":
            variants = [("no density (a flat line at zero)", "wrong_input", flat(0.0)),
                        ("a uniform density across the axis", "wrong_input", flat(1.0 / span))]
        else:
            variants = [("the uniform CDF across the axis", "wrong_input", ((gx, qs), (gx, qs)))]
        variants += [(f"{other_net} network, same property, in its own units", "wrong_input", series(f"{other_net}/{f['stat']}_{f['property']}")),
                     (("average" if other_stat == "avg" else "absolute difference") + " instead, same network and property, in its own units",
                      "wrong_input", series(f"{f['network']}/{other_stat}_{f['property']}"))]
        for key2 in dens:
            if key2 != key:
                n2, r2 = key2.split("/")
                s2, p2 = r2.split("_")
                variants.append((f"our {n2} network, {'average' if s2 == 'avg' else 'absolute difference'} of {p2}, stretched onto this axis",
                                 "wrong_input", stretched(key2)))
        variants += [("classes swapped", "near_miss", (non, sgi)),
                     ("x shifted by 1% of the axis", "near_miss", series(key, fid, dx=0.01 * span))]
        if f["kind"] == "density":
            variants += [("density x 1.05", "near_miss", series(key, fid, amp=1.05)),
                         ("density x 0.95", "near_miss", series(key, fid, amp=0.95))]
        else:
            variants += [("x scaled by 1.05", "near_miss", series(key, xscale=1.05)),
                         ("x scaled by 0.95", "near_miss", series(key, xscale=0.95))]
        controls, left_out = [], []
        for name, kind, (cs, cn) in variants:
            _, m = compose(base, layers(cs, cn), region)
            why = usable(m, om, kind)
            if why:
                left_out.append({"name": name, "kind": kind, "why": why})
                continue
            controls.append({"name": name, "kind": kind, "score": min(score(pmask, m, region))})
        entry = {"tolerance_px": TOL, "published_near_ours": s_pub, "ours_near_published": s_ours,
                 "threshold": mark(controls), "controls": controls, "controls_left_out": left_out,
                 "ours_draws_px": int(sum(int(v.sum()) for v in om.values())),
                 "labels_ours": ours_labels, "density": key, "kind": f["kind"],
                 "size": [W, H], "x_limits": [float(f"{v:.6g}") for v in f["x_limits"]],
                 "y_limits": [float(f"{v:.6g}") for v in f["y_limits"]],
                 "tick_fit_residual": {"x": float(f"{f['fit']['x_residual']:.3g}"), "y": float(f"{f['fit']['y_residual']:.3g}"),
                                       "x_labels": f["fit"]["x_labels"], "y_labels": f["fit"]["y_labels"]},
                 "units": float(f"{e.get('units', 1.0):.6g}"), "layout": {"drawn_on_published": True}}
        if e.get("units", 1.0) != 1.0:  # sensitivity of the unit conversion: ours drawn in our own units
            _, m = compose(base, layers(*series(key, convert=False)), region)
            entry["score_without_unit_conversion"] = min(score(pmask, m, region))
        c = e.get("units", 1.0)
        if f["kind"] == "density":
            entry["off_axis"] = off_axis(e, f["x_limits"], f["y_limits"], e["on_axis"][fid], c, panel=fid)
            entry["labels"] = f["labels"]
        else:
            entry["off_axis"] = {cl: beyond(e, fid, cl) for cl in ("sgi", "nonsgi")}
            med = {}
            for cl in ("sgi", "nonsgi"):  # the published median: where the drawn CDF crosses 0.5
                d = np.array(f["curves"][cl]["data"])
                o = np.argsort(d[:, 1], kind="mergesort")
                # ours: the median of the pairs themselves (table1.json), the number the text claims use
                med[cl] = {"published": float(f"{np.interp(0.5, d[o, 1], d[o, 0]):.4g}"),
                           "ours": float(f"{row[f'{cl}_median'] * c:.4g}"),
                           "one_pixel": float(f"{abs(bx):.3g}")}
            entry["medians"] = med
        result[fid] = entry
        Image.fromarray(img).save(out_dir / f"{fid}_ours.png")
        Image.fromarray(overlay(pub, img)).save(out_dir / f"{fid}_overlay.png")
    # the medians read from the published CDFs (S17-S32) against ours, as values
    fields = []
    for f in figs:
        if f["kind"] == "ecdf":
            m = result[f"figS{f['number']}"]["medians"]
            for cl, lab in (("sgi", "SGI"), ("nonsgi", "non-SGI")):
                fields.append({"name": f"Fig. S{f['number']} {f['network']} {f['stat']} {f['property']}, {lab} median",
                               "expected": f"{m[cl]['published']:.4g}", "observed": f"{m[cl]['ours']:.4g}",
                               "tolerance": {"abs": m[cl]["one_pixel"]}})
    result["supp_medians"] = {"fields": fields}
    return result


def auc_fields(comp, suffix):
    """Area under each of our curves against the area read from the published curve (2 decimals), with
    the range of our five repeats as the field's noise."""
    names = {"fig2": ("SSL", "SVM"), "fig3": ("SSL", "SVM"), "fig4": ("SSL", "SVM"), "fig5": ("SSL weighted", "SSL binary")}
    fields = []
    for fid, (bl, rd) in names.items():
        c = comp[f"{fid}{suffix}"]
        for colour, lab in (("blue", bl), ("red", rd)):
            fields.append({"name": f"Fig. {fid[3:]}, {lab}", "expected": f"{c['published_auc_read'][colour]:.2f}",
                           "observed": f"{c['ours_auc'][colour]:.2f}", "noise": {"runs": c["ours_auc_repeats"][colour]}})
    return {"fields": fields}


def main(pub_dir, cal_path, roc_path, dens_path, out, *variants):
    """variants: NAME=ROC.json for networks other than the Methods' (drawn as figN_NAME_*.png);
    --supplement S1.DOC and --table1 TABLE1.json for Figs S1-S32."""
    variants = list(variants)
    opts = {}
    for flag in ("--supplement", "--table1"):
        if flag in variants:
            i = variants.index(flag)
            opts[flag] = variants[i + 1]
            del variants[i:i + 2]
    pub_dir, od = Path(pub_dir), Path(out)
    (od / "figures").mkdir(parents=True, exist_ok=True)
    cal = json.loads(Path(cal_path).read_text())
    dens = json.loads(Path(dens_path).read_text())
    rocs = {"methods": json.loads(Path(roc_path).read_text())}
    for v in variants:
        name, _, path = v.partition("=") if "=" in v else (Path(v).stem[len("roc_"):], "", v)
        rocs[name] = json.loads(Path(path).read_text())
    comp = {}
    for fid in ROC_FIGS:
        comp[fid] = roc_figure(pub_dir, cal, rocs, "methods", od / "figures", fid)
    comp["auc_methods"] = auc_fields(comp, "")
    for name in rocs:
        if name == "methods":
            continue
        for fid in ROC_FIGS:
            comp[f"{fid}_{name}"] = roc_figure(pub_dir, cal, rocs, name, od / "figures", fid, f"_{name}")
        comp[f"auc_{name}"] = auc_fields(comp, f"_{name}")
    comp.update(fig6(pub_dir, cal, dens, od / "figures"))
    if "--supplement" in opts:
        comp.update(supplement(opts["--supplement"], dens, json.loads(Path(opts["--table1"]).read_text()), od / "figures"))
    (od / "comparison.json").write_text(json.dumps(comp, indent=1) + "\n")
    for k, v in ((k, v) for k, v in comp.items() if "published_near_ours" in v):
        print(f"{k:8s} {min(v['published_near_ours'], v['ours_near_published']):.3f} "
              f"(pub {v['published_near_ours']:.3f}, ours {v['ours_near_published']:.3f}) mark {v['threshold']}  "
              + "; ".join(f"{c['name'][:28]} {c['score']:.3f}" for c in v["controls"]))


if __name__ == "__main__":
    main(*sys.argv[1:])
