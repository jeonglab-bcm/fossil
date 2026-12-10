"""Draw our recall-precision curves into the paper's own vector Figs 3-6.

The published figures are gnuplot drawings in the PDF. For a figure of ours we take the PDF page,
remove every line drawn inside each panel's axes box (redaction of line art only; the text stays),
draw the box, ticks, grid and legend samples back from the page's own drawing list, and draw our
curves with the published line width and dash pattern of each series. MuPDF then renders the page
region at the 600 dpi of published.py, so ours has the published pixel size, axes, grid, legend and
line styles by construction, and no published curve ink is left.

The overlay is the published region in light grey with our curves on top, one colour per series
(red, blue, green, magenta in legend order) and each in its published dash pattern; a key strip
below the figure names the series of each colour.
"""
import io

import numpy as np
import pymupdf
from PIL import Image

from extract_published_curves import FIGURES, axes_boxes
from published import VECTOR

DPI = 600
GRID_DASH = "[ .233 .466 ] 0"
OVERLAY_COLORS = [(0.86, 0.0, 0.0), (0.0, 0.35, 0.86), (0.0, 0.55, 0.0), (0.78, 0.0, 0.78)]


def _is_curve(d):
    """A stroked run of line segments inside the box that is not grid, axis or tick (as extract_published_curves)."""
    its = d["items"]
    if d["type"] != "s" or not its or any(i[0] != "l" for i in its) or d.get("dashes") == GRID_DASH:
        return False
    return not (len(its) <= 2 and all(abs(a.x - b.x) < 0.01 or abs(a.y - b.y) < 0.01 for _, a, b in its))


def _legend_samples(d):
    """The legend sample of a curve drawing: its chains that are a single horizontal segment."""
    chains, cur = [], []
    for it in d["items"]:
        if cur and (abs(cur[-1][2].x - it[1].x) > 0.05 or abs(cur[-1][2].y - it[1].y) > 0.05):
            chains.append(cur)
            cur = []
        cur.append(it)
    chains.append(cur)
    return [c[0] for c in chains if len(c) == 1 and abs(c[0][1].y - c[0][2].y) < 0.01]


def _num(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") or "0"


def _stroke(page, segments_or_paths, width, dashes, color, clip=None):
    """PDF content that strokes polylines given in page (y-down) coordinates."""
    inv = ~page.transformation_matrix
    out = ["q"]
    if clip is not None:
        a, b = pymupdf.Point(clip.x0, clip.y1) * inv, pymupdf.Point(clip.x1, clip.y0) * inv
        out.append(f"{_num(a.x)} {_num(a.y)} {_num(b.x - a.x)} {_num(b.y - a.y)} re W n")
    dash = dashes if dashes and dashes != "[] 0" else "[] 0"
    out.append(f"{_num(width)} w {dash} d 0 J 0 j {_num(color[0])} {_num(color[1])} {_num(color[2])} RG")
    for path in segments_or_paths:
        for k, (x, y) in enumerate(path):
            p = pymupdf.Point(x, y) * inv
            out.append(f"{_num(p.x)} {_num(p.y)} {'m' if k == 0 else 'l'}")
    out.append("S Q")
    return "\n".join(out) + "\n"


def _append_content(doc, page, text):
    page.wrap_contents()
    xref = doc.get_new_xref()
    doc.update_object(xref, "<<>>")
    doc.update_stream(xref, text.encode("latin-1"))
    refs = " ".join(f"{x} 0 R" for x in page.get_contents()) + f" {xref} 0 R"
    doc.xref_set_key(page.xref, "Contents", f"[{refs}]")


def _render(page, fig, alpha=False):
    rect = pymupdf.Rect(*VECTOR[int(fig[3:])][1])
    pix = page.get_pixmap(dpi=DPI, clip=rect, alpha=alpha)
    return Image.open(io.BytesIO(pix.tobytes("png")))


def data_to_page(curve, box, axes):
    (xlo, xhi), (ylo, yhi) = axes["x"], axes["y"]
    x0, y0, x1, y1 = box
    c = np.asarray(curve, dtype=float)
    return np.c_[x0 + (c[:, 0] - xlo) / (xhi - xlo) * (x1 - x0), y1 - (c[:, 1] - ylo) / (yhi - ylo) * (y1 - y0)]


def draw(pdf, fig, ours, published):
    """Return (ours_image, overlay_image, outside) for one figure.

    ours: {"fig3.a": {"Local": Nx2 array, ...}, ...}; published: published_curves.json.
    outside: {panel key: number of our curve points outside the published axis limits}.
    """
    page_no, ylo_page, yhi_page, panels = FIGURES[fig]
    doc = pymupdf.open(pdf)
    page = doc[page_no]
    drawings = page.get_drawings()
    boxes = axes_boxes(drawings, ylo_page, yhi_page)
    furniture = []
    for b in boxes:
        for d in drawings:
            r = d["rect"]
            if not (r.x0 >= b.x0 - 3 and r.x1 <= b.x1 + 3 and r.y0 >= b.y0 - 3 and r.y1 <= b.y1 + 3) or d["type"] != "s":
                continue
            if _is_curve(d):
                leg = _legend_samples(d)
                if leg:
                    furniture.append((d, [[(s[1].x, s[1].y), (s[2].x, s[2].y)] for s in leg]))
                continue
            paths = []
            for it in d["items"]:
                if it[0] == "l":
                    paths.append([(it[1].x, it[1].y), (it[2].x, it[2].y)])
                elif it[0] == "re":
                    q = it[1]
                    paths.append([(q.x0, q.y0), (q.x1, q.y0), (q.x1, q.y1), (q.x0, q.y1), (q.x0, q.y0)])
                else:
                    raise ValueError(f"{fig}: unexpected drawing item {it[0]}")
            furniture.append((d, paths))
        # Remove all line art that touches the inside of the box; text is kept.
        page.add_redact_annot(pymupdf.Rect(b.x0 + 0.2, b.y0 + 0.2, b.x1 - 0.2, b.y1 - 0.2))
    page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE,
                          graphics=pymupdf.PDF_REDACT_LINE_ART_REMOVE_IF_TOUCHED,
                          text=pymupdf.PDF_REDACT_TEXT_NONE)
    content = "".join(_stroke(page, paths, d.get("width") or 0, d.get("dashes"), d.get("color") or (0, 0, 0))
                      for d, paths in furniture)

    # Our curves, in the published style of each series; and the same in colour for the overlay.
    overlay_doc = pymupdf.open()
    ov_page = overlay_doc.new_page(width=page.mediabox.width, height=page.mediabox.height)
    ov_page.set_cropbox(page.cropbox)
    ov_content = ""
    outside = {}
    for b, p in zip(boxes, panels):
        key = f"{fig}.{p}"
        pub = published[key]
        clip = pymupdf.Rect(*pub["box"])
        n_out = 0
        for i, (name, c) in enumerate(ours[key].items()):
            style = pub["series"][name]["style"]
            c = np.asarray(c, dtype=float)
            (xlo, xhi), (ylo, yhi) = pub["axes"]["x"], pub["axes"]["y"]
            n_out += int(((c[:, 0] < xlo - 1e-9) | (c[:, 0] > xhi + 1e-9) | (c[:, 1] < ylo - 1e-9) | (c[:, 1] > yhi + 1e-9)).sum())
            pts = data_to_page(c, pub["box"], pub["axes"])
            content += _stroke(page, [pts.tolist()], style["width"], style["dashes"], (0, 0, 0), clip)
            ov_content += _stroke(ov_page, [pts.tolist()], max(style["width"], 0.35), style["dashes"],
                                  OVERLAY_COLORS[i % len(OVERLAY_COLORS)], clip)
        outside[key] = n_out
    _append_content(doc, page, content)
    ours_img = _render(page, fig).convert("RGB")

    _append_content(overlay_doc, ov_page, ov_content)
    curves = _render(ov_page, fig, alpha=True).convert("RGBA")
    pub_img = _render(pymupdf.open(pdf)[page_no], fig).convert("L")
    grey = Image.fromarray((np.asarray(pub_img, dtype=float) * 0.45 + 140).astype(np.uint8)).convert("RGBA")
    overlay = Image.alpha_composite(grey, curves).convert("RGB")
    # The key: which colour is which series of ours, panel by panel (the published legend is the grey one).
    import pixels
    lines = []
    for p in panels:
        runs = [(f"({p}) ours:", (60, 60, 60))]
        for i, name in enumerate(ours[f"{fig}.{p}"]):
            col = OVERLAY_COLORS[i % len(OVERLAY_COLORS)]
            runs.append((f"{['red', 'blue', 'green', 'magenta'][i % 4]} = {name}", tuple(int(round(255 * v)) for v in col)))
        lines.append(runs)
    overlay = pixels.add_key(overlay, lines, scale=4)
    return ours_img, overlay, outside
