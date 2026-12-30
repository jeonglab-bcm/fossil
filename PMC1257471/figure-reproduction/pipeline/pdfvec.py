"""Read drawings and text out of a PDF page (PyMuPDF) as plain Python data, and map axes from ticks."""
import fitz


def _flat(x):
    if isinstance(x, (int, float, str)) or x is None:
        return x
    if isinstance(x, (fitz.Point, fitz.Rect)):
        return [float(v) for v in x]
    if isinstance(x, fitz.Quad):
        return [_flat(x.ul), _flat(x.ur), _flat(x.ll), _flat(x.lr)]
    if isinstance(x, (list, tuple)):
        return [_flat(v) for v in x]
    return str(x)


def load_page(pdf, number):
    """Drawings (in drawing order) and text spans of page `number` (1-based)."""
    doc = fitz.open(pdf)
    page = doc[number - 1]
    drawings = []
    for i, d in enumerate(page.get_drawings()):
        drawings.append({"i": i, "type": d.get("type"), "color": _flat(d.get("color")), "fill": _flat(d.get("fill")),
                         "width": d.get("width"), "dashes": d.get("dashes"), "rect": _flat(d["rect"]),
                         "items": _flat(d["items"])})
    spans = []
    for b in page.get_text("dict")["blocks"]:
        for line in b.get("lines", []):
            for s in line["spans"]:
                if s["text"].strip():
                    spans.append({"text": s["text"].strip(), "bbox": list(s["bbox"]), "dir": list(line["dir"]),
                                  "size": s["size"], "font": s["font"]})
    return {"rect": _flat(page.rect), "drawings": drawings, "spans": spans}


def numeric_labels(spans):
    """Numeric text spans with their centres; a minus-sign span just before a number is joined to it."""
    out = []
    minus = [s for s in spans if s["text"] in ("−", "-", "–")]
    for s in spans:
        t = s["text"].replace("−", "-").replace(",", "")
        try:
            v = float(t)
        except ValueError:
            continue
        b = s["bbox"]
        horizontal = abs(s["dir"][0]) > 0.5
        for m in minus:
            mb = m["bbox"]
            if horizontal and abs(mb[2] - b[0]) < 1.5 and abs((mb[1] + mb[3]) / 2 - (b[1] + b[3]) / 2) < 3:
                v, b = -abs(v), [mb[0], b[1], b[2], b[3]]
            if not horizontal and abs(mb[1] - b[3]) < 1.5 and abs((mb[0] + mb[2]) / 2 - (b[0] + b[2]) / 2) < 3:
                v, b = -abs(v), [b[0], b[1], b[2], mb[3]]
        out.append({"value": v, "text": t, "cx": (b[0] + b[2]) / 2, "cy": (b[1] + b[3]) / 2, "bbox": b,
                    "horizontal": horizontal})
    return out


def fit_axis(ticks, labels, tol=4.0):
    """Linear map position -> value from tick positions and the labels nearest to them.

    ticks: positions along the axis; labels: (position, value). Returns (slope, intercept, residual, n)."""
    pairs = []
    for pos, val in labels:
        near = min(ticks, key=lambda t: abs(t - pos)) if ticks else None
        if near is not None and abs(near - pos) <= tol:
            pairs.append((near, val))
    pairs = sorted(set(pairs))
    if len(pairs) < 2:
        raise ValueError(f"fewer than two labelled ticks: {pairs}")
    n = len(pairs)
    mx = sum(p for p, _ in pairs) / n
    my = sum(v for _, v in pairs) / n
    sxx = sum((p - mx) ** 2 for p, _ in pairs)
    slope = sum((p - mx) * (v - my) for p, v in pairs) / sxx
    icpt = my - slope * mx
    resid = max(abs(slope * p + icpt - v) for p, v in pairs)
    return slope, icpt, resid, n


def segments(drawing):
    return [(it[1], it[2]) for it in drawing["items"] if it[0] == "l"]


def close(c, ref, tol=0.06):
    return c is not None and all(abs(a - b) < tol for a, b in zip(c, ref))
