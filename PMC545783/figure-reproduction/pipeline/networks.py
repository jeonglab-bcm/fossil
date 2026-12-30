"""Read the network drawings of Figures 2 and 3 from the PDF's vector paths.

Gene boxes are rounded rectangles (four arcs and four sides). The edges of the GGM are solid
polylines that start and end on a box; the metabolic pathway is drawn with dashed arrows and is
left out. The lettering is outlined, so the names of the boxes are given here by position: the
three drawings share one layout, and BOXES lists each box by its place in a 0..1 frame spanned by
the outermost gene boxes (read from the published picture).

Six boxes stand for several genes ("GGPPS 2,6,8,10,11,12", "DPPS1,3", "GGPPS3,4", "GGPPS1,5,9"),
so the drawings give edges between boxes, not always between genes.
"""

from __future__ import annotations

import numpy as np

from frames import PANELS

# box name -> genes it stands for (names as in Table 1)
GROUPS = {
    "GGPPS2,6,8,10,11,12": ["GGPPS2", "GGPPS6", "GGPPS8", "GGPPS10", "GGPPS11", "GGPPS12"],
    "DPPS1,3": ["DPPS1", "DPPS3"],
    "GGPPS3,4": ["GGPPS3", "GGPPS4"],
    "GGPPS1,5,9": ["GGPPS1", "GGPPS5", "GGPPS9"],
}


# box name -> centre in the 0..1 frame spanned by the centres of the outermost boxes
BOXES = {
    "DXPS1": (0.0, 0.0), "DXPS2": (0.149, 0.0), "DXPS3": (0.298, 0.0), "AACT1": (0.744, 0.0),
    "AACT2": (0.958, 0.0), "DXR": (0.14, 0.116), "HMGS": (0.847, 0.137), "MCT": (0.149, 0.221),
    "HMGR1": (0.753, 0.274), "HMGR2": (0.949, 0.274), "CMK": (0.149, 0.326), "MK": (0.851, 0.411),
    "MECPS": (0.144, 0.421), "HDS": (0.149, 0.516), "MPDC1": (0.753, 0.558), "MPDC2": (0.958, 0.558),
    "HDR": (0.149, 0.611), "IPPI1": (0.149, 0.705), "IPPI2": (0.851, 0.705), "GPPS": (0.037, 0.832),
    "UPPS1": (0.544, 0.842), "FPPS1": (0.86, 0.874), "FPPS2": (1.0, 0.874), "DPPS2": (0.544, 0.916),
    "GGPPS2,6,8,10,11,12": (0.037, 0.995), "PPDS1": (0.223, 1.0), "PPDS2": (0.344, 1.0),
    "GGPPS1,5,9": (0.544, 1.0), "DPPS1,3": (0.781, 1.0), "GGPPS3,4": (0.972, 1.0),
}


def name_boxes(boxes):
    """Name each box by the nearest entry of BOXES; every name must be used exactly once."""
    c = np.array([[(b[0] + b[2]) / 2, (b[1] + b[3]) / 2] for b in boxes])
    nc = (c - c.min(axis=0)) / (c.max(axis=0) - c.min(axis=0))
    keys = list(BOXES)
    ref = np.array([BOXES[k] for k in keys])
    pick = np.abs(nc[:, None, :] - ref[None, :, :]).sum(axis=2).argmin(axis=1)
    if len(boxes) != len(keys) or len(set(pick.tolist())) != len(keys):
        raise ValueError(f"expected {len(keys)} gene boxes, each matched once; found {len(boxes)}")
    return {k: keys[p] for k, p in enumerate(pick)}


def box_of(gene):
    for b, genes in GROUPS.items():
        if gene in genes:
            return b
    return gene


def _rounded_boxes(drawings, clip):
    """Bounding boxes of the sub-paths that are rounded rectangles of gene-box size."""
    out = []
    for d in drawings:
        if d["type"] not in ("s", "fs") or (d.get("dashes") or "[] 0") != "[] 0":
            continue
        its = d["items"]
        k = 0
        while k + 8 <= len(its):
            kinds = "".join(i[0] for i in its[k:k + 8])
            ends = [(i[1], i[-1]) for i in its[k:k + 8]]
            closed = all(abs(ends[n][1].x - ends[(n + 1) % 8][0].x) < 0.01 and abs(ends[n][1].y - ends[(n + 1) % 8][0].y) < 0.01
                         for n in range(8))
            # the eight items must join into one closed outline: a line drawn just before a box in
            # the same path is an edge of the network, not a side of the box
            if kinds in ("clclclcl", "lclclclc") and closed:
                pts = [p for i in its[k:k + 8] for p in i[1:] if hasattr(p, "x")]
                xs, ys = [p.x for p in pts], [p.y for p in pts]
                box = (min(xs), min(ys), max(xs), max(ys))
                sides = [i for i in its[k:k + 8] if i[0] == "l"]
                straight = all(abs(i[1].x - i[2].x) < 0.01 or abs(i[1].y - i[2].y) < 0.01 for i in sides)
                arcs = [i for i in its[k:k + 8] if i[0] == "c"]
                small = all(abs(i[1].x - i[4].x) < 6 and abs(i[1].y - i[4].y) < 6 for i in arcs)
                if straight and small and 8 < box[3] - box[1] < 30 and 15 < box[2] - box[0] < 90 \
                        and clip[0] <= box[0] and box[2] <= clip[2] and clip[1] <= box[1] and box[3] <= clip[3]:
                    out.append((box, id(d), k))
                    k += 8
                    continue
            k += 1
    return out


def _segments(drawings, clip, box_items):
    segs = []
    for d in drawings:
        if d["type"] != "s" or (d.get("dashes") or "[] 0") != "[] 0" or abs((d.get("width") or 0) - 0.6) > 0.2:
            continue
        skip = set()
        for _, did, k in box_items:
            if did == id(d):
                skip.update(range(k, k + 8))
        for n, it in enumerate(d["items"]):
            if it[0] != "l" or n in skip:
                continue
            p, q = it[1], it[2]
            if all(clip[0] <= v.x <= clip[2] and clip[1] <= v.y <= clip[3] for v in (p, q)):
                segs.append(((p.x, p.y), (q.x, q.y)))
    return segs


def _dist_to_box(pt, box):
    dx = max(box[0] - pt[0], 0, pt[0] - box[2])
    dy = max(box[1] - pt[1], 0, pt[1] - box[3])
    inside = min(pt[0] - box[0], box[2] - pt[0], pt[1] - box[1], box[3] - pt[1])
    return float(np.hypot(dx, dy)) if (dx or dy) else -float(inside)


def read_network(page, name):
    clip = PANELS[name][1]
    drawings = page.get_drawings()
    found = _rounded_boxes(drawings, clip)
    boxes = sorted(set(b for b, _, _ in found), key=lambda b: (round(b[1]), b[0]))
    segs = _segments(drawings, clip, found)
    # join segments into polylines at shared end points
    nodes = {}

    def node(p):
        for k, v in nodes.items():
            if abs(v[0] - p[0]) < 0.35 and abs(v[1] - p[1]) < 0.35:
                return k
        nodes[len(nodes)] = p
        return len(nodes) - 1

    adj = {}
    for p, q in segs:
        a, b = node(p), node(q)
        if a == b:
            continue
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    def box_at(pt):
        dist, k = min((abs(_dist_to_box(pt, b)), k) for k, b in enumerate(boxes))
        return k if dist < 1.2 else None  # one edge of Fig. 3a stops 1.04 pt short of its box

    # a polyline runs from one box to another; a point on a box border always ends it, so two
    # edges that leave a box at the same point stay two edges
    terminal = {k: box_at(p) for k, p in nodes.items()}
    label = name_boxes(boxes)
    edges, loose, used = [], [], set()
    for start in [k for k in adj if terminal[k] is not None]:
        for first in adj[start]:
            if (start, first) in used:
                continue
            path, prev, cur = [start, first], start, first
            used.add((start, first))
            while terminal[cur] is None and len(adj[cur]) == 2:
                nxt = next(v for v in adj[cur] if v != prev)
                prev, cur = cur, nxt
                path.append(cur)
            used.add((cur, prev))
            if terminal[cur] is None or terminal[cur] == terminal[start]:
                loose.append([[round(v, 2) for v in nodes[path[0]]], [round(v, 2) for v in nodes[path[-1]]]])
                continue
            a, b = terminal[start], terminal[cur]
            edges.append({"boxes": sorted([label.get(a, a), label.get(b, b)], key=str),
                          "line_pt": [[round(v, 2) for v in nodes[k]] for k in path]})
    return {"boxes_pt": [[round(v, 2) for v in b] for b in boxes],
            "box_names": [label.get(k) for k in range(len(boxes))],
            "edges": sorted((e["boxes"] for e in edges), key=str),
            "lines": sorted(edges, key=lambda e: str(e["boxes"])), "loose_lines": loose, "segments": len(segs)}
