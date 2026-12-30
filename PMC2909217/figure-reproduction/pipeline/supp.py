"""Additional file 1, Figs S1-S32: the published drawings as numbers.

The 32 figures are vector drawings (EMF) inside the Word file, so the axes, the tick labels, the
curves and the KSStat / P-value labels can be read exactly; nothing is traced from pixels.

    figures(doc_bytes) -> list of 32 dicts:
      number, kind ("density" | "ecdf"), stat ("avg" | "diff"), property, network ("binary" | "weighted"),
      size (W, H), box (l, t, r, b) in pixels of the drawing, x / y: value = a + b * pixel (from the tick
      marks and their labels), fit residuals, curves {"sgi": ..., "nonsgi": ...} with "colour", the points in
      pixels and in data units (densities: SGI blue, non-SGI red dashed, as the captions say; CDFs: SGI red,
      non-SGI blue, as their legends show),
      labels {"D": str, "P": str} (S1-S16), drawing (lines, filled polygons and texts shifted to the drawing's origin)
"""
from __future__ import annotations

import re

import numpy as np

import emf

PROPS = ("degree", "closeness", "betweenness", "clustering")


def layout(number):
    """S1-S8 densities binary, S9-S16 densities weighted (avg, diff per property);
    S17-S32 CDFs: per property avg binary, avg weighted, diff binary, diff weighted."""
    k = number - 1
    if k < 16:
        return "density", ("avg", "diff")[k % 2], PROPS[(k % 8) // 2], ("binary", "weighted")[k // 8]
    k -= 16
    return "ecdf", ("avg", "diff")[(k % 4) // 2], PROPS[k // 4], ("binary", "weighted")[k % 2]


def _num(s):
    s = s.strip().replace("\u2212", "-")
    return float(s) if re.fullmatch(r"-?\d+(\.\d+)?([eE][-+]?\d+)?", s) else None


def _fit(ticks, labels):
    """value = a + b * pixel from tick-mark positions and the (position, value) of the labels: each label
    goes to its nearest tick after the median label offset is removed."""
    ticks = np.array(sorted(set(round(t, 2) for t in ticks)))
    lp = np.array([p for p, _ in labels])
    lv = np.array([v for _, v in labels])
    near = np.array([ticks[np.argmin(abs(ticks - p))] for p in lp])
    off = np.median(near - lp)
    px = np.array([ticks[np.argmin(abs(ticks - (p + off)))] for p in lp])
    b, a = np.polyfit(px, lv, 1)
    resid = float(np.max(abs(a + b * px - lv)))
    return float(a), float(b), resid, len(lp)


def read(e, number):
    p = emf.parse(e)
    l0, t0 = p["bounds"][0], p["bounds"][1]
    W, H = p["bounds"][2] - l0 + 1, p["bounds"][3] - t0 + 1
    # filled polygons are the white backgrounds of the axes and the legend: not curves; kept apart, with
    # their place in the drawing order, so that the legend's white box can be drawn over what lies under it
    lines = [{**ln, "order": i, "pts": [(x - l0, y - t0) for x, y in ln["pts"]]} for i, ln in enumerate(p["lines"]) if not ln["polygon"]]
    polygons = [{"order": i, "pts": [(x - l0, y - t0) for x, y in ln["pts"]]} for i, ln in enumerate(p["lines"]) if ln["polygon"]]
    texts = [{**t, "x": t["x"] - l0, "y": t["y"] - t0} for t in p["texts"]]
    segs = []  # black segments
    for ln in lines:
        if ln["colour"] == (0, 0, 0):
            segs += list(zip(ln["pts"][:-1], ln["pts"][1:]))
    long_ = [s for s in segs if max(abs(s[0][0] - s[1][0]), abs(s[0][1] - s[1][1])) > 0.5 * min(W, H)]
    xs = [q[0] for s in long_ for q in s]
    ys = [q[1] for s in long_ for q in s]
    box = (min(xs), min(ys), max(xs), max(ys))
    l, t, r, b = box
    short = [s for s in segs if 2 <= max(abs(s[0][0] - s[1][0]), abs(s[0][1] - s[1][1])) <= 12]
    xt = [s[0][0] for s in short if s[0][0] == s[1][0] and min(abs(s[0][1] - b), abs(s[1][1] - b)) <= 1
          and l - 1 <= s[0][0] <= r + 1]
    yt = [s[0][1] for s in short if s[0][1] == s[1][1] and min(abs(s[0][0] - l), abs(s[1][0] - l)) <= 1
          and t - 1 <= s[0][1] <= b + 1]
    xl = [(tx["x"], _num(tx["text"])) for tx in texts if _num(tx["text"]) is not None and tx["y"] > b and l - 30 <= tx["x"] <= r + 10]
    yl = [(tx["y"], _num(tx["text"])) for tx in texts if _num(tx["text"]) is not None and tx["x"] < l and t - 15 <= tx["y"] <= b + 15]
    # MATLAB's exponent: "x 10" followed by the power, below the right end of the x axis
    scale = 1.0
    for i, tx in enumerate(texts):
        if tx["text"].strip() == "x 10" and i + 1 < len(texts) and _num(texts[i + 1]["text"]) is not None:
            scale = 10.0 ** _num(texts[i + 1]["text"])
            xl = [q for q in xl if abs(q[0] - texts[i + 1]["x"]) > 1e-6 or q[1] != _num(texts[i + 1]["text"])]
    ax, bx, rx, nx = _fit(xt, xl)
    ay, by, ry, ny = _fit(yt, yl)
    ax, bx, rx = ax * scale, bx * scale, rx * scale
    kind, stat, prop, net = layout(number)
    curves = {}
    blue, red = (0, 0, 255), (255, 0, 0)
    for name, col in ((("sgi", blue), ("nonsgi", red)) if kind == "density" else (("sgi", red), ("nonsgi", blue))):
        cl = [ln for ln in lines if ln["colour"] == col]
        if kind == "ecdf":  # leave the legend's sample line (two points) out
            cl = [ln for ln in cl if len(ln["pts"]) > 2]
        pts = [q for ln in cl for q in ln["pts"]]
        curves[name] = {"colour": "blue" if col == blue else "red", "px": pts, "segments": [ln["pts"] for ln in cl], "width": cl[0]["width"] if cl else 1,
                        "data": [(ax + bx * x, ay + by * y) for x, y in pts]}
    labels = {}
    for tx in texts:
        m = re.match(r"\s*(KSStat|P-value)\s*=\s*(\S+)", tx["text"])
        if m:
            labels["D" if m.group(1) == "KSStat" else "P"] = m.group(2)
    return {"number": number, "kind": kind, "stat": stat, "property": prop, "network": net, "size": (W, H), "box": box,
            "x": (ax, bx), "y": (ay, by), "fit": {"x_residual": rx, "x_labels": nx, "y_residual": ry, "y_labels": ny},
            "x_limits": (ax + bx * l, ax + bx * r), "y_limits": (ay + by * b, ay + by * t),
            "curves": curves, "labels": labels, "lines": lines, "texts": texts, "polygons": polygons,
            "title": next((tx["text"] for tx in texts if "Network" in tx["text"]), "")}


def figures(doc: bytes):
    es = emf.extract(doc)
    if len(es) != 32:
        raise SystemExit(f"Additional file 1: expected 32 drawings, found {len(es)}")
    return [read(e, k + 1) for k, e in enumerate(es)]
