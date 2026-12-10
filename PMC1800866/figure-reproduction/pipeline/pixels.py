"""Shared pixel tools: masks, two-way tolerance scores, line rasterising, overlays."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt

TOL_PX = 2


def within(a, b, tol=TOL_PX):
    """Share of the True pixels of mask ``a`` within ``tol`` px of a True pixel of mask ``b``."""
    if not a.any():
        return float("nan")
    if not b.any():
        return 0.0
    d = distance_transform_edt(~b)
    return float((d[a] <= tol).mean())


def two_way(pub, ours, tol=TOL_PX):
    return {"published_near_ours": within(pub, ours, tol), "ours_near_published": within(ours, pub, tol)}


def score(pub, ours, tol=TOL_PX):
    s = two_way(pub, ours, tol)
    return min(s.values()), s


def line_mask(shape, xy_px, width=2):
    """Rasterise a polyline (list of (x, y) pixel coordinates) into a boolean mask."""
    im = Image.new("L", (shape[1], shape[0]), 0)
    if len(xy_px) >= 2:
        ImageDraw.Draw(im).line([tuple(map(float, p)) for p in xy_px], fill=255, width=width)
    return np.array(im) > 0


def overlay(published_gray, ours_mask, color=(220, 0, 0)):
    """Published image in grey with our trace on top in a contrasting colour."""
    base = np.stack([published_gray] * 3, axis=-1).astype(np.uint8)
    base[ours_mask] = color
    return Image.fromarray(base)


def draw_on(base_rgb, masks_colors):
    arr = np.array(base_rgb.convert("RGB"))
    for m, c in masks_colors:
        arr[m] = c
    return Image.fromarray(arr)


def add_key(img, lines, scale=1, title="Key to the overlay: published in grey; ours in colour"):
    """Append a key strip below an overlay: each line is a list of (text, (r, g, b)) runs, written in
    their colour with PIL's built-in bitmap font (deterministic on every machine) and enlarged by an
    integer ``scale`` with nearest-neighbour, so the strip reads at the overlay's resolution."""
    from PIL import ImageFont
    font = ImageFont.load_default_imagefont()
    rows = [[(title, (60, 60, 60))]] + lines
    lh = 14
    w = max(img.size[0] // scale, 1)
    strip = Image.new("RGB", (w, lh * len(rows) + 4), (255, 255, 255))
    d = ImageDraw.Draw(strip)
    for i, runs in enumerate(rows):
        x = 4
        for text, col in runs:
            d.text((x, 2 + i * lh), text, fill=tuple(col), font=font)
            x += int(d.textlength(text, font=font)) + 6
    strip = strip.resize((strip.size[0] * scale, strip.size[1] * scale), Image.NEAREST)
    out = Image.new("RGB", (img.size[0], img.size[1] + strip.size[1]), (255, 255, 255))
    out.paste(img.convert("RGB"), (0, 0))
    out.paste(strip, (0, img.size[1]))
    return out
