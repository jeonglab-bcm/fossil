"""Read numbers off a figure picture through its tick calibration (calibrate.py), so that the
published figures and ours can be compared in data units as well as in pixels.

  density_curve(img, cal, mask_x)   Fig. 2: the density curve of one panel, its mean, median, SD and peak
  box_stats(img, cal, k)            Fig. 3: the box edges and median line of box k, in data units
  centre_line(img, cal)             Fig. 1: the median ink row in each column, in data units

All read ink (grey below 170) inside the panel box, 2 px in from the frame.
"""
import numpy as np

INK = 170


def to_data(cal, axis, pixel):
    c = cal[axis]
    return c["at0"] + c["per_px"] * np.asarray(pixel, dtype=float)


def to_px(cal, axis, value):
    c = cal[axis]
    return (np.asarray(value, dtype=float) - c["at0"]) / c["per_px"]


def density_curve(img, cal, mask_x=()):
    """The curve as the topmost ink pixel in each column; columns in mask_x (the vertical line at 2)
    are interpolated, columns without ink are 0. Returns x, f and the moments of f."""
    x0, x1, y0, y1 = cal["box"]
    cols = np.arange(x0 + 2, x1 - 1)
    ink = img[y0 + 2:y1 - 1, :] < INK
    top = np.full(len(cols), np.nan)
    for i, c in enumerate(cols):
        if any(lo <= c <= hi for lo, hi in mask_x):
            continue
        rows = np.where(ink[:, c])[0]
        top[i] = rows.min() + y0 + 2 if len(rows) else np.inf
    f = np.where(np.isinf(top), 0.0, to_data(cal, "y", np.where(np.isfinite(top), top, 0)))
    f = np.where(np.isnan(top), np.nan, f)
    bad = np.isnan(f)
    if bad.any():
        f[bad] = np.interp(cols[bad], cols[~bad], f[~bad])
    f = np.clip(f, 0, None)
    x = to_data(cal, "x", cols)
    dx = abs(cal["x"]["per_px"])
    mass = float(f.sum() * dx)
    mean = float((x * f).sum() * dx / mass)
    sd = float(np.sqrt(((x - mean) ** 2 * f).sum() * dx / mass))
    cdf = np.cumsum(f) / f.sum()
    median = float(np.interp(0.5, cdf, x))
    return {"mean": mean, "median": median, "sd": sd, "peak": float(f.max()), "peak_at": float(x[f.argmax()]), "mass": mass,
            "x_ink": [float(x[f > 0].min()), float(x[f > 0].max())] if (f > 0).any() else None}


def box_stats(img, cal, k, skip_rows=()):
    """Box k (1-based group): horizontal lines that span both bands 0.25 to 0.35 group units either side
    of the centre (the box edges and the median; the whisker and its staples are narrower). Lines are
    runs of rows; the median is the thickest. skip_rows: rows of a reference line to leave out."""
    x0, x1, y0, y1 = cal["box"]
    c = float(to_px(cal, "x", k))
    unit = abs(1 / cal["x"]["per_px"])
    bands = [np.arange(int(round(c - 0.35 * unit)), int(round(c - 0.25 * unit)) + 1),
             np.arange(int(round(c + 0.25 * unit)), int(round(c + 0.35 * unit)) + 1)]
    rows = []
    for y in range(y0 + 2, y1 - 1):
        if any(lo <= y <= hi for lo, hi in skip_rows):
            continue
        if all((img[y, b] < INK).mean() >= 0.8 for b in bands):
            rows.append(y)
    runs = []
    for y in rows:
        if runs and y == runs[-1][-1] + 1:
            runs[-1].append(y)
        else:
            runs.append([y])
    if len(runs) < 3:
        return {"lines": [[r[0], r[-1]] for r in runs], "ok": False}
    med = max(range(len(runs)), key=lambda i: len(runs[i]))
    above, below = runs[:med], runs[med + 1:]
    if not above or not below:
        return {"lines": [[r[0], r[-1]] for r in runs], "ok": False}
    centre = lambda r: (r[0] + r[-1]) / 2  # noqa: E731
    q3 = float(to_data(cal, "y", centre(above[-1])))
    q1 = float(to_data(cal, "y", centre(below[0])))
    return {"q1": q1, "median": float(to_data(cal, "y", centre(runs[med]))), "q3": q3, "iqr": q3 - q1,
            "lines": [[r[0], r[-1]] for r in runs], "ok": True}


def centre_line(img, cal):
    """The median ink row of each column inside the box, in data units (nan where a column has none)."""
    x0, x1, y0, y1 = cal["box"]
    cols = np.arange(x0 + 2, x1 - 1)
    ink = img[y0 + 2:y1 - 1, :] < INK
    out = np.full(len(cols), np.nan)
    for i, c in enumerate(cols):
        r = np.where(ink[:, c])[0]
        if len(r):
            out[i] = float(np.median(r)) + y0 + 2
    return to_data(cal, "x", cols), to_data(cal, "y", out), out
