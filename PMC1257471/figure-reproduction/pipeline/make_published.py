#!/usr/bin/env python3
"""Render the article's figures from its PDF into published/figure-N.png (300 dpi), the frames our results are drawn on.

  make_published.py ARTICLE.pdf PUBLISHED_VALUES.json OUT_DIR

Run by hand once (the pictures are committed; the article is CC BY 2.0). The part of the page that is cut out for
each figure is the "pages" block of the published values, so a point of the PDF page maps to a pixel exactly.
"""
import json
import sys
from pathlib import Path

import fitz

DPI = 300
pdf, values, out = sys.argv[1:4]
doc = fitz.open(pdf)
pages = json.load(open(values))["pages"]
Path(out).mkdir(parents=True, exist_ok=True)
for name, p in pages.items():
    pix = doc[p["page"] - 1].get_pixmap(clip=fitz.Rect(*p["clip_pt"]), dpi=DPI, alpha=False)
    pix.save(str(Path(out) / f"figure-{name[3:]}.png"))
    print(name, pix.width, pix.height)
