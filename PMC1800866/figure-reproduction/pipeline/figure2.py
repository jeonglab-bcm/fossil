#!/usr/bin/env python3
"""Fig. 2: our site and chain coverage counts drawn as bars, and marked on the published figure.

The counts are compared as values (the published bars carry printed labels). Here they are drawn:
fig2_ours.png draws our bars in place of the published ones on a copy of the published picture
(so it is on the published frame by construction); fig2_overlay.png marks our bar tops (red:
covered, blue: total) on the published image. The y map comes from the tick labels and the bar
baseline of the 600 x 211 JPEG: (a) 0 at row 188 and 500 at row 40; (b) 0 at row 189 and 350 at
row 38.5. The bars sit at a 51 px pitch, 29 px wide, from x 42 (a) and 348 (b).

Usage: figure2.py PUBLISHED_JPG TABLES_JSON OUT_DIR
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ORDER = ["Overall", "Zn4", "Zn3", "Zn2", "Zn1"]
LEGEND = (158, 237, 80, 110)  # x0, x1, y0, y1 of the legend box of (a); (b) is 307 px to the right
CAL = {"sites": (188.0, 40.0, 500.0, 42), "chains": (189.0, 38.5, 350.0, 348)}  # y0 row, top row, top value, first bar x


def row(kind, v):
    y0, yt, vt, _ = CAL[kind]
    return y0 - v / vt * (y0 - yt)


def fill_beside(rgb, xa, xb, i):
    """The panel fill of each row in the gap beside a bar: left of it, or right of the first bar."""
    cols = rgb[:, xb + 10:xb + 17] if i == 0 else rgb[:, xa - 14:xa - 7]
    return np.median(cols, axis=1)


def published_top(rgb, xa, xb, base, i):
    """Top row of a published bar, with its shadow and any count printed above it."""
    g = rgb[:, xa - 5:xb + 8].mean(axis=2)
    ref = fill_beside(rgb, xa, xb, i).mean(axis=1)[:, None]
    ink = (np.abs(g - ref) > 8).any(axis=1)
    y = base
    while y > 0 and ink[y]:
        y -= 1
    top = y + 1
    for yy in range(y, max(0, y - 14), -1):  # a count printed just above a short bar
        if ink[yy]:
            top = yy
    return top - 1


def main(pub, tables, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    fig2 = json.load(open(tables))["fig2"]
    im = Image.open(pub).convert("RGB")
    dr = ImageDraw.Draw(im)
    for kind in ("sites", "chains"):
        x0 = CAL[kind][3]
        for i, k in enumerate(ORDER):
            c = fig2[kind][k]
            xa, xb = x0 + 51 * i, x0 + 51 * i + 29
            for v, col in ((c["covered"], (220, 0, 0)), (c["covered"] + c["not_covered"], (0, 90, 220))):
                y = row(kind, v)
                dr.line([(xa - 3, y), (xb + 3, y)], fill=col, width=2)
    import pixels
    im = pixels.add_key(im, [[("red = our covered count (top of the dark bar)", (220, 0, 0))],
                             [("blue = our total, covered + not covered (top of the bar)", (0, 90, 220))]],
                        title="Key: the published figure as printed; our bar tops in colour")
    im.save(out / "fig2_overlay.png")

    # Ours: the published picture with each published bar erased (the panel fill copied from the gap
    # beside the bar, row by row, so the faint grid stays) and our bar drawn in its place, covered in the
    # published dark grey and not covered in the published light grey, with our counts printed on it.
    pub_rgb = np.array(Image.open(pub).convert("RGB"))
    arr = pub_rgb.copy()
    font = ImageFont.load_default(size=9)
    for kind in ("sites", "chains"):
        x0 = CAL[kind][3]
        base = int(round(CAL[kind][0]))
        for i, k in enumerate(ORDER):
            xa, xb = x0 + 51 * i, x0 + 51 * i + 29
            ref = fill_beside(pub_rgb, xa, xb, i).astype(np.uint8)
            top = published_top(pub_rgb, xa, xb, base, i)
            c = fig2[kind][k]
            ours_top = int(row(kind, c["covered"] + c["not_covered"])) - 12  # room for a count printed above
            y0 = max(0, min(top, ours_top))
            arr[y0:base + 1, xa - 5:xb + 8] = ref[y0:base + 1, None, :]
        im2 = Image.fromarray(arr)
        dr2 = ImageDraw.Draw(im2)
        for i, k in enumerate(ORDER):
            c = fig2[kind][k]
            xa, xb = x0 + 51 * i, x0 + 51 * i + 29
            ytop_c, ytop_t = row(kind, c["covered"]), row(kind, c["covered"] + c["not_covered"])
            if c["not_covered"]:
                dr2.rectangle([xa, ytop_t, xb, ytop_c], fill=(238, 238, 238), outline=(64, 64, 64))
            if c["covered"]:
                dr2.rectangle([xa, ytop_c, xb, base], fill=(88, 88, 88), outline=(64, 64, 64))
            # Counts are printed where the published figure prints them: centred on their segment (light on
            # the dark covered part, mid grey on the light part); a light segment thinner than the text has its
            # count on its top edge.
            for v, y_hi, y_lo, col in ((c["covered"], ytop_c, base, (238, 238, 238)), (c["not_covered"], ytop_t, ytop_c, (110, 110, 110))):
                if not v:
                    continue
                y = (y_hi + y_lo) / 2
                if col[0] < 200 and y_lo - y_hi < 7:  # a thin light segment: the count in dark grey on its top edge, as published
                    col, y = (60, 60, 60), y_hi - 3
                dr2.text(((xa + xb) / 2, y), str(v), fill=col, font=font, anchor="mm")
        arr = np.array(im2)
    lx0, lx1, ly0, ly1 = LEGEND
    for dx in (0, 307):  # the legends stay as published
        arr[ly0:ly1, lx0 + dx:lx1 + dx] = pub_rgb[ly0:ly1, lx0 + dx:lx1 + dx]
    Image.fromarray(arr).save(out / "fig2_ours.png")
    layout = {"drawn_on_published": True}
    json.dump({"a": {"layout": dict(layout, axes=[{"axis": "x", "published": ORDER, "ours": ORDER},
                                                  {"axis": "y", "published": [0, 500], "ours": [0, 500]}])},
               "b": {"layout": dict(layout, axes=[{"axis": "x", "published": ORDER, "ours": ORDER},
                                                  {"axis": "y", "published": [0, 350], "ours": [0, 350]}])}},
              open(out / "fig2_layout.json", "w"), indent=1)
    print(json.dumps(fig2))


if __name__ == "__main__":
    main(*sys.argv[1:4])
