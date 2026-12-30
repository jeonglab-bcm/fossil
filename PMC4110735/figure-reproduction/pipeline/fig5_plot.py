"""Fig. 5: our re-measured times drawn on the published axes and compared with the published curves.

The published points are read off the figure (marker centres; PUBLISHED below). Our times come from
timing.py on another machine and other implementations, so each method's times are multiplied by one
constant, fitted by least squares on log10 times against the published readings (timing-and-estimation.md).
The scaled times are then compared with the published readings, size by size; the constants, the
per-size ratios (a constant ratio would mean the same growth) and the growth exponents are reported.

fig5_ours.png: the published figure with its two curves removed and ours drawn in their place, with the
published markers (circles for ARACNE, asterisks for GeCON), cut at the axes box; fig5_overlay.png: the
published curves and ours in the convention of the other overlays (cyan: paper only, red: ours only,
black: both). Points of ours above the published y limit are counted, not clipped.

Usage: fig5_plot.py PUBLISHED_DIR TIMING.json OUTDIR
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figscore as fs

# Marker centres read off the published figure (x: genes, y: seconds) with the tick-fitted axes; GeCON at
# 250 and 1000 genes sits on the zero line and cannot be read to better than about 0.5 s, so it has no value.
PUBLISHED = {
    "sizes": [250, 1000, 1500, 2000, 2585, 3000],
    "aracne": [4.5, 17.0, 34.0, 61.0, 103.0, 256.0],
    "gecon": [None, None, 1.9, 3.0, 5.0, 11.2],
}
READ_TOL_S = 1.0  # a marker centre is read to about 3 px; one pixel is 0.33 s


def slope(sizes, t):
    """Growth exponent: the least-squares slope of log time on log genes."""
    ok = [i for i, v in enumerate(t) if v]
    return round(float(np.polyfit(np.log([sizes[i] for i in ok]), np.log([t[i] for i in ok]), 1)[0]), 3)


def main():
    pubdir, timing, outdir = sys.argv[1:4]
    img = fs.load_rgb(os.path.join(pubdir, "fig5.jpg"))
    box = fs.frame_box(img)
    xt = fs.match_ticks(img, box, "x", [500, 1000, 1500, 2000, 2500, 3000], (178.0, 3043.0), search=15)
    yt = fs.match_ticks(img, box, "y", [50, 100, 150, 200, 250], (-1.0, 260.0), search=15)
    ax, bx, rx = fs.fit_axis([p for _, p in xt], [v for v, _ in xt])
    ay, by, ry = fs.fit_axis([p for _, p in yt], [v for v, _ in yt])
    x0, x1, y0, y1 = [int(round(v)) for v in box]
    ylim = [round((y1 - by) / ay, 2), round((y0 - by) / ay, 2)]  # seconds at the bottom and top of the axes box
    xlim = [round((x0 - bx) / ax, 1), round((x1 - bx) / ax, 1)]
    tim = json.load(open(timing))
    rows = {r["genes"]: r for r in tim["rows"]}
    sizes = PUBLISHED["sizes"]
    res = {"axes": {"x_ticks": len(xt), "y_ticks": len(yt), "x_residual_px": round(rx, 6), "y_residual_px": round(ry, 6),
                    "x_limits": xlim, "y_limits": ylim},
           "published": PUBLISHED, "ours": {}, "scale": {}, "ratios": {}, "scaled": {}, "growth_exponent": {}, "fields": [],
           "read_tolerance_s": READ_TOL_S}
    for m, key in (("aracne", "aracne_total_s"), ("gecon", "gecon_s")):
        ours = np.array([rows[s][key] for s in sizes])
        pub = PUBLISHED[m]
        ok = [i for i, v in enumerate(pub) if v is not None]
        c = 10 ** float(np.mean([np.log10(pub[i]) - np.log10(ours[i]) for i in ok]))
        res["scale"][m] = round(c, 3)
        res["ours"][m] = [round(float(v), 4) for v in ours]
        res["ratios"][m] = [round(pub[i] / ours[i], 2) if pub[i] else None for i in range(len(sizes))]
        res["scaled"][m] = [round(float(v * res["scale"][m]), 2) for v in ours]
        res["growth_exponent"][m] = {"published": slope(sizes, pub), "ours": slope(sizes, [float(v) if pub[i] else None for i, v in enumerate(ours)])}
        res["fields"] += [{"name": f"{'ARACNE' if m == 'aracne' else 'GeCON'} at {sizes[i]} genes (s, ours scaled)", "expected": f"{pub[i]:g}",
                           "observed": res["scaled"][m][i]} for i in ok]
    # the mutual-information step of minet's ARACNE alone (without its cubic data-processing-inequality pass)
    mim = [rows[s]["aracne_mim_s"] for s in sizes]
    res["aracne_mi_step_only"] = {"ours": mim, "growth_exponent": slope(sizes, mim),
                                  "ratios": [round(PUBLISHED["aracne"][i] / mim[i], 1) for i in range(len(sizes))]}
    res["points_outside_published_limits"] = {m: int(sum(not ylim[0] <= v <= ylim[1] for v in res["scaled"][m])) for m in ("aracne", "gecon")}
    inside = np.zeros(img.shape[:2], bool)
    inside[y0 + 2:y1 - 1, x0 + 2:x1 - 1] = True
    legend = np.zeros(img.shape[:2], bool)
    legend[80:230, 140:480] = True
    # the published curves: every coloured pixel (blue or red, with its anti-aliased rim) inside the axes box
    sat = img.max(2) - img.min(2)
    near_box = np.zeros(img.shape[:2], bool)  # the markers at 250 and 3000 genes sit on the frame and reach over it
    near_box[y0 - 14:y1 + 15, x0 - 14:x1 + 15] = True
    trace = ndimage.binary_dilation(sat > 25, iterations=3) & near_box & ~legend & (sat > 12)
    pub_mask = (sat > 90) & inside & ~legend

    def curve(m, colour, canvas):
        d = ImageDraw.Draw(canvas)
        pts = [(ax * s + bx, ay * y + by) for s, y in zip(sizes, res["scaled"][m])]
        d.line(pts, fill=colour, width=3)
        for x, y in pts:
            if m == "aracne":
                d.ellipse([x - 10, y - 10, x + 10, y + 10], outline=colour, width=3)
            else:  # the published asterisk: four strokes
                for ang in (0, 45, 90, 135):
                    dx, dy = 10 * np.cos(np.radians(ang)), 10 * np.sin(np.radians(ang))
                    d.line([(x - dx, y - dy), (x + dx, y + dy)], fill=colour, width=3)

    our_mask = np.zeros(img.shape[:2], bool)
    clean = img.copy()
    clean[trace] = 255
    for m, col in (("aracne", (0, 0, 255)), ("gecon", (255, 0, 0))):
        layer = Image.new("L", (img.shape[1], img.shape[0]), 255)
        curve(m, 0, layer)
        mk = (np.asarray(layer) < 128) & inside & ~legend  # cut at the axes box; the legend stays the published one
        clean[mk] = col
        our_mask |= mk
    os.makedirs(os.path.join(outdir, "figures"), exist_ok=True)
    Image.fromarray(clean.astype(np.uint8)).save(os.path.join(outdir, "figures", "fig5_ours.png"))
    fs.save_overlay(img, pub_mask, our_mask, os.path.join(outdir, "figures", "fig5_overlay.png"))
    res["pixels"] = fs.score(pub_mask, our_mask)
    res["faster"] = {str(s): bool(rows[s]["gecon_s"] < rows[s]["aracne_total_s"]) for s in sizes}
    res["aracne_over_gecon"] = {str(s): round(rows[s]["aracne_total_s"] / rows[s]["gecon_s"], 2) for s in sizes}
    json.dump(res, open(os.path.join(outdir, "fig5.json"), "w"), indent=1)
    print(res["scale"], res["ratios"], res["scaled"], res["growth_exponent"], res["points_outside_published_limits"], res["pixels"])


if __name__ == "__main__":
    main()
