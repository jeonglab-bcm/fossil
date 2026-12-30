"""A small reader for the EMF drawings inside Additional file 1 (a Word 97 .DOC).

    extract(doc_bytes) -> list of EMF byte strings, in document order (Figs S1-S32)
    parse(emf) -> {"bounds": (l, t, r, b), "lines": [{"colour": (r, g, b), "width": w, "style": s, "pts": [(x, y), ...], "polygon": bool}],
                   "texts": [{"x": x, "y": y, "text": str, "height": px, "angle": degrees, "align": TA_* bits}]}

Only the records these 32 drawings use are read: pens (CREATEPEN, EXTCREATEPEN), fonts
(EXTCREATEFONTINDIRECTW: height and escapement), SETTEXTALIGN, SELECTOBJECT,
MOVETOEX / LINETO, POLYLINE(16), POLYLINETO(16), POLYGON16, EXTTEXTOUTW, and the window / viewport
mapping. Coordinates are returned in device pixels of the drawing (its bounds start at the top left).
"""
from __future__ import annotations

import struct
import zlib

STOCK_BLACK_PEN = 0x80000007


def extract(doc: bytes):
    """The EMF blips of the document's drawing stream, deflated as Office stores them."""
    out, i = [], 0
    while True:
        j = doc.find(b"\x1a\xf0", i)
        if j < 0:
            break
        i = j + 1
        if j < 2 or j + 6 > len(doc):
            continue
        ln = struct.unpack("<I", doc[j + 2:j + 6])[0]
        if not 0 < ln <= len(doc) - j - 6:
            continue
        body = doc[j + 6:j + 6 + ln]
        for off in (50, 66):  # one or two 16-byte UIDs, then the 34-byte metafile header
            try:
                raw = zlib.decompress(body[off:])
            except zlib.error:
                continue
            if raw[40:44] == b" EMF":
                out.append(raw)
                break
    return out


def parse(d: bytes):
    bounds = struct.unpack("<4i", d[8:24])
    pens, cur = {}, {"colour": (0, 0, 0), "width": 1, "style": 0}
    fonts, font, align = {}, {"height": 12, "angle": 0}, 0
    win_org, win_ext, vp_org, vp_ext = (0, 0), None, (0, 0), None
    lines, texts, pos, path = [], [], None, None

    def dev(x, y):
        if win_ext and vp_ext:
            x = (x - win_org[0]) * vp_ext[0] / win_ext[0] + vp_org[0]
            y = (y - win_org[1]) * vp_ext[1] / win_ext[1] + vp_org[1]
        return (float(x), float(y))

    def emit(pts, polygon=False):
        if len(pts) > 1:
            lines.append({**cur, "pts": [dev(*p) for p in pts], "polygon": polygon})

    i = 0
    while i + 8 <= len(d):
        t, s = struct.unpack("<II", d[i:i + 8])
        b = d[i + 8:i + s]
        if t == 9:
            win_ext = struct.unpack("<2i", b[:8])
        elif t == 10:
            win_org = struct.unpack("<2i", b[:8])
        elif t == 11:
            vp_ext = struct.unpack("<2i", b[:8])
        elif t == 12:
            vp_org = struct.unpack("<2i", b[:8])
        elif t == 38:  # CREATEPEN: ihPen, style, width.x, width.y, colour
            ih, style, w, _, col = struct.unpack("<IIiiI", b[:20])
            pens[ih] = {"colour": (col & 255, col >> 8 & 255, col >> 16 & 255), "width": max(w, 1), "style": style & 15}
        elif t == 95:  # EXTCREATEPEN: ihPen, offBmi, cbBmi, offBits, cbBits, style, width, brushStyle, colour
            ih = struct.unpack("<I", b[:4])[0]
            style, w, _, col = struct.unpack("<IIII", b[20:36])
            pens[ih] = {"colour": (col & 255, col >> 8 & 255, col >> 16 & 255), "width": max(w, 1), "style": style & 15}
        elif t == 37:
            ih = struct.unpack("<I", b[:4])[0]
            if ih in pens:
                cur = dict(pens[ih])
            elif ih in fonts:
                font = fonts[ih]
            elif ih == STOCK_BLACK_PEN:
                cur = {"colour": (0, 0, 0), "width": 1, "style": 0}
        elif t == 82:  # EXTCREATEFONTINDIRECTW: ihFont, LOGFONTW (height, width, escapement in tenths of a degree, ...)
            ih, h, _, esc = struct.unpack("<Iiii", b[:16])
            fonts[ih] = {"height": abs(h) or 12, "angle": esc / 10.0}
        elif t == 22:
            align = struct.unpack("<I", b[:4])[0]
        elif t == 27:
            if path:
                emit(path)
            pos = struct.unpack("<2i", b[:8])
            path = [pos]
        elif t == 54:
            p = struct.unpack("<2i", b[:8])
            path = (path or ([pos] if pos else [])) + [p]
            pos = p
        elif t in (4, 6, 3):  # POLYLINE, POLYLINETO, POLYGON (32-bit points)
            n = struct.unpack("<I", b[16:20])[0]
            pts = [struct.unpack("<2i", b[20 + 8 * k:28 + 8 * k]) for k in range(n)]
            emit(pts + ([pts[0]] if t == 3 else []), polygon=t == 3)
        elif t in (87, 89, 86):  # POLYLINE16, POLYLINETO16, POLYGON16
            n = struct.unpack("<I", b[16:20])[0]
            pts = [struct.unpack("<2h", b[20 + 4 * k:24 + 4 * k]) for k in range(n)]
            emit(pts + ([pts[0]] if t == 86 else []), polygon=t == 86)
        elif t == 84:
            rx, ry = struct.unpack("<2i", b[28:36])
            n, off = struct.unpack("<II", b[36:44])
            x, y = dev(rx, ry)
            texts.append({"x": x, "y": y, "text": d[i + off:i + off + 2 * n].decode("utf-16le"),
                          "height": font["height"], "angle": font["angle"], "align": align})
        if t in (14, 59, 60, 62, 63, 64) and path:  # EOF or the path is closed / stroked: flush
            emit(path)
            path = None
        if t == 14 or s == 0:
            break
        i += s
    if path:
        emit(path)
    return {"bounds": bounds, "lines": lines, "texts": texts}
