"""Figs S1, S2 and S4: the medians of the published boxplots, read off the pictures.

  python3 boxplot_medians.py PUBLISHED_DIR > boxplot_medians.txt

Each panel's axis is calibrated on its tick marks (the labels are typed below); a median is the
thick horizontal line of a box. The values are typed into pipeline/paper_values.json
("figS1_medians", "figS2_medians", "figS4_medians") as read from the figure; compare.py sets
them against the medians of our runs (output/curves/figS1.csv and loo.csv). Not run by the pipeline.
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

PANELS = {  # figure: [(panel, x range of the frame's left edge, y range, tick labels top to bottom, boxes left to right, thickness)]
    "S1": [("AUC", (282, 2757), (317, 1946), [0.80, 0.78, 0.76, 0.74, 0.72, 0.70], ["1/2", "1/4", "1/8", "1/16"], 7)],
    "S2": [("A Miller -log10 p", (174, 996), (145, 893), [12, 11, 10, 9, 8], ["pathway", "gene"], 5),
           ("A Pawitan -log10 p", (1185, 2007), (146, 893), [13, 12, 11, 10, 9, 8, 7, 6], ["pathway", "gene"], 5),
           ("A Ivshina -log10 p", (2196, 3018), (160, 893), [12, 10, 8, 6], ["pathway", "gene"], 5),
           ("A Desmedt -log10 p", (3207, 4029), (145, 893), [30, 25, 20, 15, 10], ["pathway", "gene"], 5),
           ("B Miller AUC", (174, 996), (1274, 2025), [0.805, 0.800, 0.795, 0.790, 0.785, 0.780, 0.775], ["pathway", "gene"], 5),
           ("B Pawitan AUC", (1185, 2007), (1274, 2025), [0.86, 0.84, 0.82, 0.80, 0.78], ["pathway", "gene"], 5),
           ("B Ivshina AUC", (2196, 3018), (1274, 2025), [0.75, 0.74, 0.73, 0.72, 0.71, 0.70], ["pathway", "gene"], 5),
           ("B Desmedt AUC", (3207, 4029), (1274, 2025), [0.90, 0.85, 0.80], ["pathway", "gene"], 5)],
    "S4": [("A Miller -log10 p", (296, 1953), (280, 1312), [25, 20, 15, 10], ["pathway", "combined", "clinic"], 7),
           ("A Ivshina -log10 p", (2300, 3957), (280, 1312), [9, 8, 7, 6, 5, 4], ["pathway", "combined", "clinic"], 7),
           ("B Miller AUC", (302, 1959), (1916, 2947), [0.84, 0.82, 0.80, 0.78, 0.76, 0.74], ["pathway", "combined", "clinic"], 7),
           ("B Ivshina AUC", (2300, 3957), (1916, 2947), [0.71, 0.70, 0.69, 0.68, 0.67, 0.66, 0.65], ["pathway", "combined", "clinic"], 7)],
}


def clusters(idx):
    out = []
    for i in idx:
        if out and i - out[-1][-1] <= 2:
            out[-1].append(i)
        else:
            out.append([i])
    return [(c[0] + c[-1]) / 2 for c in out]


pub = sys.argv[1]
for fig, panels in PANELS.items():
    dark = np.asarray(Image.open(f"{pub}/figure-{fig}.png").convert("L")) < 110
    for name, (x0, x1), (y0, y1), labels, boxes, thick in panels:
        win = dark[y0:y1, x0:x1]
        frame = int(np.where(win.sum(0) > 0.5 * (y1 - y0))[0][0])        # the frame's left edge
        ticks = clusters(np.where(win[:, :frame].sum(1) > 0)[0] + y0)   # tick marks left of it
        if len(ticks) != len(labels):
            raise SystemExit(f"{fig} {name}: {len(ticks)} ticks found, {len(labels)} labels")
        a, b = np.polyfit(ticks, labels, 1)
        resid = float(np.max(np.abs(np.polyval([a, b], ticks) - labels)))
        lab, n = ndimage.label(ndimage.binary_opening(win[:, frame + 5:], structure=np.ones((thick, 40), bool)))
        med = sorted(((s[1].start + s[1].stop) / 2, y0 + (s[0].start + s[0].stop - 1) / 2, s[0].stop - s[0].start)
                     for s in ndimage.find_objects(lab) if s[0].stop - s[0].start <= 30)
        if len(med) != len(boxes):
            raise SystemExit(f"{fig} {name}: {len(med)} median lines found, {len(boxes)} boxes")
        print(f"Fig. {fig} {name}: tick fit residual {resid:.4f}, 1 px = {abs(a):.5f}; "
              + "; ".join(f"{bx} {a * y + b:.4f} (line {h} px thick)" for bx, (_, y, h) in zip(boxes, med)))
