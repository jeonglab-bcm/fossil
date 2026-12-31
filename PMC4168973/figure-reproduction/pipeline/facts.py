"""Numbers of the run inside hand-written prose.

results_notes.json and the READMEs' generated paragraphs quote numbers of our run. A number typed
by hand goes stale when the run changes, so the prose names the number instead:

    {m:genomic.sets.desmedt.p|p}     models.json, genomic -> sets -> desmedt -> p, as a p-value
    {c:table1_variants.miller_p53_na|d}   clinical.json
    {t:coverage.genes_on_array|d}    table3.json
    {x:arith_miss|d}                 comparison.json "facts"
    {px:fig1.E.pixels.ours_near_published|pct}   pixel_scores.json (item ids contain a dot: the
                                     first two parts of the path are the id)

Formats: p (two significant digits, 1.1e-7), p3 (three), f1 to f6 (decimals), d (integer), pct
(share as a percentage with one decimal), s (as it is). A path that does not exist stops the build.
"""
import json
import re
from pathlib import Path

FILES = {"m": "models.json", "c": "clinical.json", "t": "table3.json", "x": "comparison.json", "px": "pixel_scores.json",
         "d": "datasets.json"}
TOKEN = re.compile(r"\{(m|c|t|x|px|d):([^{}|]+)\|([a-z0-9]+)\}")


def load(output_dir):
    out = Path(output_dir)
    src = {k: json.load(open(out / f)) for k, f in FILES.items() if (out / f).exists()}
    if "x" in src:
        src["x"] = src["x"].get("facts", {})
    return src


def _p(v, digits):
    if v is None:
        return "none"
    v = float(v)
    if v >= 0.001:
        return f"{v:.{digits}g}"
    mant, exp = f"{v:.{digits - 1}e}".split("e")
    return f"{mant}e{int(exp)}"


def _get(src, key, path):
    if key not in src:
        raise SystemExit(f"facts: no source {key!r} for {path}")
    node, parts = src[key], path.split(".")
    if key == "px":  # item ids such as fig1.E
        node, parts = node[".".join(parts[:2])], parts[2:]
    for part in parts:
        if isinstance(node, list):
            node = node[int(part)]
        elif part in node:
            node = node[part]
        else:
            raise SystemExit(f"facts: {key}:{path} does not exist (at {part!r})")
    return node


def fill(text, src):
    """Replace every {source:path|format} of text."""
    def one(m):
        v, fmt = _get(src, m.group(1), m.group(2)), m.group(3)
        if fmt == "p":
            return _p(v, 2)
        if fmt == "p3":
            return _p(v, 3)
        if fmt == "d":
            return f"{int(round(float(v))):,}" if abs(float(v)) >= 10000 else str(int(round(float(v))))
        if fmt == "pct":
            return f"{100 * float(v):.1f}%"
        if fmt == "s":
            return str(v)
        if re.fullmatch(r"f[0-9]", fmt):
            return f"{float(v):.{int(fmt[1])}f}"
        raise SystemExit(f"facts: unknown format {fmt!r} in {m.group(0)}")
    return TOKEN.sub(one, text)


def fill_all(obj, src):
    """fill() on every string of a JSON value."""
    if isinstance(obj, str):
        return fill(obj, src)
    if isinstance(obj, list):
        return [fill_all(v, src) for v in obj]
    if isinstance(obj, dict):
        return {k: fill_all(v, src) for k, v in obj.items()}
    return obj
