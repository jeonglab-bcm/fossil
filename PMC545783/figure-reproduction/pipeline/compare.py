"""Draw every attempted panel on the published picture and score it against the published values.

usage: compare.py ANALYSIS.json SIMULATION.json PUBLISHED_VALUES.json PUBLISHED_DIR OUTDIR [SIMULATION_OTHER_SEED.json]

The published panels are 300 dpi renders of the paper's vector figures, and the published points,
bars, curves and edges are known in PDF points (read_published.py). Ours are put on the same
frame through each axis's tick calibration, so every picture here is drawn on a copy of the
published one (layout: drawn_on_published):

* figN_ours.png: the published panel with its data wiped and ours drawn in its place;
* figN_overlay.png: the published panel with ours on top in red (magenta for the curves).

Scores are computed on positions, not on rendered ink: the share of published points (or points
sampled every pixel along a curve) that have one of ours within the tolerance, and the reverse.
The smaller is the score. The same code scores the negative controls.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frames import DPI, PANELS, SCALE, to_px  # noqa: E402
from networks import GROUPS, box_of  # noqa: E402

TOL = 2.0                      # pixels at 300 dpi (0.17 mm)
RADIUS = 0.55 * SCALE          # the published discs are 1.05 pt wide
RED = (220, 30, 30)
MAGENTA = (200, 0, 200)
CURVE_RGB = {"standard": (35, 31, 32), "pairwise": (8, 176, 77), "latent": (5, 79, 163),
             "frequentist": (240, 77, 41)}
MEP_MODULE = ["DXR", "MCT", "CMK", "MECPS"]
MVA_MODULE = ["AACT2", "HMGS", "HMGR2", "MK", "MPDC1", "FPPS1", "FPPS2"]


def two_way(pub, ours, tol=TOL, tol_y=None):
    """Share of the published points with one of ours within tol pixels, and the reverse. With
    tol_y the tolerance is tol along x and tol_y along y (an ellipse)."""
    pub, ours = np.asarray(pub, float).reshape(-1, 2), np.asarray(ours, float).reshape(-1, 2)
    if len(pub) == 0 or len(ours) == 0:
        return 0.0, 0.0
    if tol_y is not None:
        scale = np.array([1.0, tol / tol_y])
        pub, ours = pub * scale, ours * scale
    return (float((cKDTree(ours).query(pub)[0] <= tol).mean()),
            float((cKDTree(pub).query(ours)[0] <= tol).mean()))


def axis_px(panel, axis, values, which):
    """Data values to pixels through the tick calibration value = a + b * pt."""
    pt = (np.asarray(values, float) - axis["a"]) / axis["b"]
    x0, y0 = PANELS[panel][1][:2]
    return (pt - (x0 if which == "x" else y0)) * SCALE


def box_px(panel, box_pt):
    x0, y0 = to_px(panel, box_pt[0], box_pt[1])
    x1, y1 = to_px(panel, box_pt[2], box_pt[3])
    return x0, y0, x1, y1


def discs(img, pts, colour):
    d = ImageDraw.Draw(img)
    for x, y in pts:
        d.ellipse([x - RADIUS, y - RADIUS, x + RADIUS, y + RADIUS], fill=colour)


def scatter(name, fig, key, x, y, controls, pubdir, outdir, tol=TOL, tol_y=None, fewer=None):
    p = fig[key]
    pub = np.array([to_px(name, a, b) for a, b in p["points_pt"]])
    px = axis_px(name, p["x_axis"], x, "x")

    def pts(yv):
        return np.c_[px, axis_px(name, p["y_axis"], yv, "y")]

    ours = pts(y)
    b = box_px(name, p["box_pt"])
    outside = int(((ours[:, 0] < b[0]) | (ours[:, 0] > b[2]) | (ours[:, 1] < b[1]) | (ours[:, 1] > b[3])).sum())
    img = Image.open(Path(pubdir) / f"{name}.png").convert("RGB")
    clean = img.copy()
    ImageDraw.Draw(clean).rectangle([b[0] + 3, b[1] + 3, b[2] - 3, b[3] - 3], fill=(255, 255, 255))
    discs(clean, ours, (35, 31, 32))
    clean.save(Path(outdir) / f"{name}_ours.png")
    over = img.copy()
    discs(over, ours, RED)
    over.save(Path(outdir) / f"{name}_overlay.png")
    s = two_way(pub, ours, tol, tol_y)
    res = {"tolerance_px": tol if tol_y is None else tol_y, "tolerance_x_px": tol, "dpi": DPI, "published_points": int(len(pub)), "our_points": int(len(ours)),
           "published_near_ours": round(s[0], 4), "ours_near_published": round(s[1], 4),
           "points_outside_frame": outside, "controls": {}}
    for cname, (kind, yv) in controls.items():
        c = two_way(pub, pts(yv), tol, tol_y)
        res["controls"][cname] = {"kind": kind, "score": round(min(c), 4)}
    if fewer:
        # the 39-gene run in the place of the paper and a 35-gene run in the place of ours, on the
        # same frame: what four genes fewer do to this score (a sensitivity test, not a control)
        sc = []
        for idx, yv in fewer:
            less = np.c_[px[idx], axis_px(name, p["y_axis"], yv, "y")]
            # the pairs of the four genes are in the full run only, as the paper's are in its figure
            sc.append(two_way(ours, less, tol, tol_y))
        res["four_genes_fewer"] = {"runs": len(sc),
                                   "published_near_ours": [round(a, 4) for a, _ in sc],
                                   "ours_near_published": [round(b, 4) for _, b in sc],
                                   "mean": round(float(np.mean([min(v) for v in sc])), 4),
                                   "lowest": round(float(min(min(v) for v in sc)), 4),
                                   "highest": round(float(max(min(v) for v in sc)), 4)}
    return res


def sample(line, step=1.0):
    """Points every `step` pixels along a polyline."""
    line = np.asarray(line, float)
    out = [line[:1]]
    for a, b in zip(line[:-1], line[1:]):
        n = max(int(np.ceil(np.hypot(*(b - a)) / step)), 1)
        t = np.linspace(0, 1, n + 1)[1:, None]
        out.append(a + t * (b - a))
    return np.vstack(out)


def clip_line(line, box):
    line = np.asarray(line, float)
    keep = (line[:, 0] >= box[0] - 0.5) & (line[:, 0] <= box[2] + 0.5) & (line[:, 1] >= box[1] - 0.5) & (line[:, 1] <= box[3] + 0.5)
    return line[keep]


def curves_panel(name, p, ours_xy, controls, pubdir, outdir, other=None):
    b = box_px(name, p["box_pt"])
    pub = {m: clip_line([to_px(name, x, y) for x, y in c["pt"]], b) for m, c in p["curves"].items()}

    def to_lines(xy):
        return {m: clip_line(np.c_[axis_px(name, p["x_axis"], v[0], "x"), axis_px(name, p["y_axis"], v[1], "y")], b)
                for m, v in xy.items()}

    def score(lines, ref=None):
        ref = pub if ref is None else ref
        near_p, near_o, n_p, n_o = 0.0, 0.0, 0, 0
        for m in ref:
            sp, so = sample(ref[m]), sample(lines[m])
            a, c = two_way(sp, so)
            near_p += a * len(sp)
            near_o += c * len(so)
            n_p += len(sp)
            n_o += len(so)
        return near_p / n_p, near_o / n_o

    ours = to_lines(ours_xy)
    img = Image.open(Path(pubdir) / f"{name}.png").convert("RGB")
    clean = img.copy()
    label = clean.crop((int(b[2] - 32 * SCALE), int(b[3] - 20 * SCALE), int(b[2] - 2 * SCALE), int(b[3] - 3 * SCALE)))
    ImageDraw.Draw(clean).rectangle([b[0] + 3, b[1] + 3, b[2] - 3, b[3] - 3], fill=(255, 255, 255))
    clean.paste(label, (int(b[2] - 32 * SCALE), int(b[3] - 20 * SCALE)))
    d = ImageDraw.Draw(clean)
    for m in ("standard", "pairwise", "latent", "frequentist"):
        d.line([tuple(q) for q in ours[m]], fill=CURVE_RGB[m], width=4, joint="curve")
    clean.save(Path(outdir) / f"{name}_ours.png")
    over = img.copy()
    d = ImageDraw.Draw(over)
    for m in ours:
        d.line([tuple(q) for q in ours[m]], fill=MAGENTA, width=2)
    over.save(Path(outdir) / f"{name}_overlay.png")
    s = score(ours)
    per = {m: round(min(two_way(sample(pub[m]), sample(ours[m]))), 4) for m in pub}
    res = {"tolerance_px": TOL, "dpi": DPI, "published_near_ours": round(s[0], 4),
           "ours_near_published": round(s[1], 4), "per_method": per, "controls": {}}
    for cname, (kind, xy) in controls.items():
        res["controls"][cname] = {"kind": kind, "score": round(min(score(to_lines(xy))), 4)}
    if other:
        # our curves of another seed against our curves, for the methods both runs have: what the
        # choice of the 100 random graphs alone does to this score (a sensitivity test, not a control)
        o = to_lines(other)
        res["other_seed"] = {"methods": sorted(o), "score": round(min(score(ours, o)), 4),
                             "ours_against_published_same_methods": round(min(score(ours, {m: pub[m] for m in o})), 4)}
    return res


def bars_panel(name, p, counts, pubdir, outdir):
    img = Image.open(Path(pubdir) / f"{name}.png").convert("RGB")
    bars = [box_px(name, b) for b in p["bars_pt"]]
    base = bars[0][3]
    tops = axis_px(name, p["y_axis"], counts, "y")
    clean = img.copy()
    ImageDraw.Draw(clean).rectangle([bars[0][0] - 3, min(b[1] for b in bars) - 3, bars[-1][2] + 3, base + 2], fill=(255, 255, 255))
    over = img.copy()
    for im, colour in ((clean, (35, 31, 32)), (over, RED)):
        d = ImageDraw.Draw(im)
        for b, t in zip(bars, tops):
            d.rectangle([min(b[0], b[2]), min(t, base), max(b[0], b[2]), max(t, base)], outline=colour, width=2)
    clean.save(Path(outdir) / f"{name}_ours.png")
    over.save(Path(outdir) / f"{name}_overlay.png")
    return {"published_counts": p["counts"], "our_counts": [int(c) for c in counts],
            "published_total": int(sum(p["counts"])), "our_total": int(sum(counts)),
            "top_outside_frame": int(sum(c > 200 for c in counts))}


def box_edges(gene_edges):
    return sorted({tuple(sorted((box_of(a), box_of(b)))) for a, b in gene_edges if box_of(a) != box_of(b)})


def induced(gene_edges, module):
    """Edges among a module and the genes joined to it: the subgraph a panel of Figure 3 shows."""
    keep = set(module)
    for a, b in gene_edges:
        if a in module or b in module:
            keep.update((a, b))
    return [e for e in gene_edges if e[0] in keep and e[1] in keep]


def network_panel(name, p, gene_edges, pubdir, outdir):
    names = p["box_names"]
    centre = {n: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for n, b in zip(names, p["boxes_pt"])}
    box = dict(zip(names, p["boxes_pt"]))
    ours = box_edges(gene_edges)
    pub = sorted(tuple(e) for e in p["edges"])
    img = Image.open(Path(pubdir) / f"{name}.png").convert("RGB")
    clean = img.copy()
    d = ImageDraw.Draw(clean)
    for line in p["lines"]:
        d.line([to_px(name, x, y) for x, y in line["line_pt"]], fill=(255, 255, 255), width=5)

    def ends(a, b):
        """The segment between two box centres, cut at the box borders."""
        (xa, ya), (xb, yb) = centre[a], centre[b]

        def leave(bx, x, y, dx, dy):
            ts = []
            if dx:
                ts += [((bx[0] if dx < 0 else bx[2]) - x) / dx]
            if dy:
                ts += [((bx[1] if dy < 0 else bx[3]) - y) / dy]
            t = min(v for v in ts if v > 0)
            return x + t * dx, y + t * dy

        p0 = leave(box[a], xa, ya, xb - xa, yb - ya)
        p1 = leave(box[b], xb, yb, xa - xb, ya - yb)
        return [to_px(name, *p0), to_px(name, *p1)]

    over = img.copy()
    for im, colour, w in ((clean, (35, 31, 32), 3), (over, RED, 3)):
        d = ImageDraw.Draw(im)
        for a, b in ours:
            d.line(ends(a, b), fill=colour, width=w)
    clean.save(Path(outdir) / f"{name}_ours.png")
    over.save(Path(outdir) / f"{name}_overlay.png")
    both = sorted(set(pub) & set(ours))
    return {"published_edges": len(pub), "our_edges": len(ours), "shared": len(both),
            "published_only": [list(e) for e in sorted(set(pub) - set(ours))],
            "ours_only": [list(e) for e in sorted(set(ours) - set(pub))],
            "our_gene_edges": len(gene_edges)}


def main(analysis, simulation, published, pubdir, outdir, seed2=None):
    an = json.load(open(analysis))
    sim = json.load(open(simulation))
    pub = json.load(open(published))
    Path(outdir).mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)
    ar = np.abs(np.array(an["correlation"]))
    fr, lat, st = an["frequentist"], an["latent"], an["standard"]
    var = an["variant_theta"]
    panels = {}

    def shuffled(v):
        return rng.permutation(np.asarray(v, float))

    lf = an["leave_four_out"]

    def fewer(key):
        return [(np.array(e["pairs"]), np.array(e[key], float)) for e in lf if key in e]

    edge = np.array(fr["edge"], float)
    padj = np.array(fr["p_adjusted"])
    panels["fig4a"] = scatter("fig4a", pub["fig4"], "a", ar, edge, {
        "edges shuffled over the gene pairs": ("wrong_input", shuffled(edge)),
        "conventional GGM edges": ("wrong_input", np.array(st["edge"], float)),
        "level 0.01 instead of 0.05": ("near_miss", (padj < 0.01).astype(float)),
        "level 0.10 instead of 0.05": ("near_miss", (padj < 0.10).astype(float)),
    }, pubdir, outdir, fewer=fewer("edge"))
    tb, ta = np.array(lat["theta_before"]), np.array(lat["theta_after"])
    panels["fig4b"] = scatter("fig4b", pub["fig4"], "b", ar, tb, {
        "theta shuffled over the gene pairs": ("wrong_input", shuffled(tb)),
        "theta after attaching (panel c)": ("wrong_input", ta),
        "the 39 genes alone, no candidate genes": ("near_miss", np.array(lat["theta_model_only"])),
        "candidate genes with theta 0.1": ("near_miss", np.array(var["theta_candidates_0.1"])),
    }, pubdir, outdir, fewer=fewer("theta_before"))
    panels["fig4c"] = scatter("fig4c", pub["fig4"], "c", ar, ta, {
        "theta shuffled over the gene pairs": ("wrong_input", shuffled(ta)),
        "theta before attaching (panel b)": ("wrong_input", tb),
        "candidate genes with theta 0.9": ("near_miss", np.array(var["theta_after_candidates_0.9"])),
    }, pubdir, outdir, fewer=fewer("theta_after"))
    sedge = np.array(st["edge"], float)
    panels["fig1a"] = scatter("fig1a", pub["fig1"], "a", ar, sedge, {
        "edges shuffled over the gene pairs": ("wrong_input", shuffled(sedge)),
        "frequentist modified GGM edges": ("wrong_input", edge),
        "no edge at all": ("wrong_input", np.zeros_like(sedge)),
    }, pubdir, outdir, fewer=fewer("standard_edge"))
    prob = np.array(st["bootstrap"])
    # one standard error of a share of 100 bootstrap samples at 0.5 is 0.05, which is 24 pixels on
    # this axis; two bootstrap runs cannot agree more closely than that
    tol_c = 24.0
    panels["fig1c"] = scatter("fig1c", pub["fig1"], "c", ar, prob, {
        "estimates shuffled over the gene pairs": ("wrong_input", shuffled(prob)),
        "theta of the latent random graph": ("wrong_input", tb),
        "estimates times 0.8": ("near_miss", prob * 0.8),
        "estimates times 1.2, capped at 1": ("near_miss", np.minimum(prob * 1.2, 1.0)),
    }, pubdir, outdir, tol=TOL, tol_y=tol_c)
    bars = bars_panel("fig1b", pub["fig1"]["b"], st["histogram"], pubdir, outdir)

    # Figure 6
    k = np.arange(1, sim["pairs"] + 1)

    def roc(g):
        return {m: (v["fpr"], v["tpr"]) for m, v in sim["gammas"][g]["methods"].items()}

    def prop(g):
        return {m: (k, v["proportion_true"]) for m, v in sim["gammas"][g]["methods"].items()}

    sim2 = json.load(open(seed2)) if seed2 else None

    def scaled(xy, c):
        return {m: (v[0], np.asarray(v[1]) * c) for m, v in xy.items()}

    def swap(xy, a, b):
        out = dict(xy)
        out[a], out[b] = xy[b], xy[a]
        return out

    gs = ["2.5", "1.5", "0.5"]
    for g in gs:
        others = [h for h in gs if h != g]
        for row, fn, tag in (("a", roc, "fig6a"), ("b", prop, "fig6b")):
            name = tag + g.replace(".", "")
            ctr = {f"our curves for gamma = {h}": ("wrong_input", fn(h)) for h in others}
            ctr["conventional and frequentist curves exchanged"] = ("near_miss", swap(fn(g), "standard", "frequentist"))
            ctr["our curves times 0.95"] = ("near_miss", scaled(fn(g), 0.95))
            other = None
            if sim2:
                o = sim2["gammas"][g]["methods"]
                other = {m: ((v["fpr"], v["tpr"]) if row == "a" else (k, v["proportion_true"])) for m, v in o.items()}
            panels[name] = curves_panel(name, pub["fig6"][f"{row}.{g}"], fn(g), ctr, pubdir, outdir, other)

    # Figures 2 and 3
    net = an["network"]
    fe = [tuple(e) for e in net["frequentist_edges"]]
    networks = {
        "fig2": network_panel("fig2", pub["fig2"], [tuple(e) for e in net["bootstrap_edges_0.8"]], pubdir, outdir),
        "fig3a": network_panel("fig3a", pub["fig3a"], induced(fe, MEP_MODULE), pubdir, outdir),
        "fig3b": network_panel("fig3b", pub["fig3b"], induced(fe, MVA_MODULE), pubdir, outdir),
    }
    pu = {tuple(e) for e in pub["fig3a"]["edges"]} | {tuple(e) for e in pub["fig3b"]["edges"]}
    ou = set(box_edges(fe))
    networks["fig3"] = {"published_edges": len(pu), "our_edges": len(ou), "shared": len(pu & ou),
                        "published_only": [list(e) for e in sorted(pu - ou)],
                        "ours_only": [list(e) for e in sorted(ou - pu)], "groups": GROUPS}

    # do our correlations sit on the published points' x positions? (log scale against raw scale)
    p4 = pub["fig4"]["a"]
    px_pub = np.sort(np.array([to_px("fig4a", a, b)[0] for a, b in p4["points_pt"]]))

    def on_published(values):
        px = axis_px("fig4a", p4["x_axis"], np.abs(np.array(values)), "x")
        k = np.clip(np.searchsorted(px_pub, px), 1, len(px_pub) - 1)
        d = np.minimum(np.abs(px - px_pub[k - 1]), np.abs(px - px_pub[k]))
        return {"within_0.25_px": round(float((d <= 0.25).mean()), 4), "largest_px": round(float(d.max()), 3)}

    x_positions = {"log_scale": on_published(an["correlation"]), "raw_scale": on_published(an["correlation_raw_scale"]),
                   "published_points": int(len(px_pub)), "our_pairs": int(len(an["correlation"]))}
    out = {"tolerance_px": TOL, "dpi": DPI, "x_positions": x_positions, "panels": panels, "bars": {"fig1b": bars}, "networks": networks}
    Path(outdir, "comparison.json").write_text(json.dumps(out, indent=1))
    for n, p in panels.items():
        print(n, p["published_near_ours"], p["ours_near_published"], {c: v["score"] for c, v in p["controls"].items()})
    print(bars)
    for n, p in networks.items():
        print(n, {k2: v for k2, v in p.items() if k2 != "groups"})


if __name__ == "__main__":
    main(*sys.argv[1:7])
