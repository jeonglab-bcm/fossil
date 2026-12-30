"""Build the results page from results.json and the run's comparison.

Usage: build_page.py RESULTS_JSON RUN_OUTPUT_DIR OUT_DIR   (writes OUT_DIR/index.html)

Every verdict and number on the page is read from results.json (verdicts computed there by check_results.py)
or, for the facts in the prose, from the run (build_results.facts_of); the prose that is not a number comes from
results_notes.json ("page"). The paper has no data figure (Figs 1 to 3 are diagrams), so the page shows its two
tables in the paper's layout, the paper's value above ours, shaded where ours differs, and one drawing of ours:
every printed exponent of Web Table A against our p-value. The drawing is inline SVG, so the page holds no
image and is the same text on every machine. It links ../results.css like the site's other results pages.
"""
import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_results import field_matches  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from session_page import with_session  # noqa: E402  the session card and session.html

esc = html.escape
STAMP = {"exact": ("agrees", "Exact"), "agrees": ("agrees", "Agrees"), "partly": ("partly", "Partly agrees"),
         "inconclusive": ("partly", "Inconclusive"), "differs": ("differs", "Differs")}
PHASE = {"All": "All", "G1": "G1", "S": "S", "SG2": "S/G2", "G2M": "G2/M", "MG1": "M/G1"}
STYLE = """<style>
table.cells { border-collapse: collapse; font-family: var(--font-outlier); font-size: var(--text-xs); }
table.cells th, table.cells td { padding: 3px 8px; text-align: left; vertical-align: top; border-top: var(--rule-hair) solid var(--color-rule); }
table.cells th { font-weight: 500; color: var(--color-muted); white-space: nowrap; }
table.cells td.num { text-align: right; white-space: nowrap; }
table.cells td.off, table.cells span.off { background: var(--color-paper-3); font-weight: 500; }
table.cells td small, table.cells span small { color: var(--color-muted); }
table.cells span.m { display: inline-block; margin: 0 10px 2px 0; padding: 0 3px; white-space: nowrap; }
table.cells span.gone { font-style: italic; }
.cellgrid { display: grid; gap: var(--space-lg); }
ul.fields { margin: var(--space-xs) 0 0; padding-left: 1.1em; font-size: var(--text-xs); }
svg.scatter { width: 100%; max-width: 640px; height: auto; font-family: var(--font-outlier); font-size: 11px; color: var(--color-ink); }
svg.scatter .band { fill: var(--color-paper-3); }
svg.scatter .dot { fill: var(--color-accent); fill-opacity: 0.75; }
svg.scatter .miss { fill: none; stroke: var(--color-ink); stroke-width: 1.2; }
svg.scatter .axis { stroke: currentColor; stroke-width: 1; fill: none; }
svg.scatter .grid { stroke: var(--color-rule); stroke-width: 1; }
svg.scatter text { fill: currentColor; }
</style>"""


def with_install_block(page):
    """The repository's "Install" block (tools/site_install.py, from package/README.md), placed as that
    tool places it, so the page the pipeline writes equals the committed one."""
    tools = HERE.parents[2] / "tools"
    if not (tools / "site_install.py").is_file():
        return page
    sys.path.insert(0, str(tools))
    import site_install

    want = site_install.block(HERE.parents[1].name)
    page = site_install.BLOCK.sub("", page)
    if want and site_install.ANCHOR in page:
        page = page.replace(site_install.ANCHOR, site_install.ANCHOR + "    " + want, 1)
    return page


def stamp(v):
    if v == "not_attempted":
        return '<span class="stamp" data-v="running">Not attempted</span>'
    cls, word = STAMP[v]
    return f'<span class="stamp" data-v="{cls}">{esc(word)}</span>'


def worst(vs):
    order = ["differs", "inconclusive", "partly", "agrees", "exact"]
    vs = [v for v in vs if v in order]
    return min(vs, key=order.index) if vs else "not_attempted"


def ok(f):
    return field_matches(f, f.get("tolerance") or {"printed": True})


def hits(it):
    f = it["values"]["fields"]
    return sum(ok(x) for x in f), len(f)


def measure(it):
    if it["method"] == "values":
        h, n = hits(it)
        return f"{h} of {n} values as printed"
    if it["method"] == "check":
        return it["check"]["detail"]
    return ""


def fmt(v):
    if isinstance(v, float):
        return f"{v:.4g}"
    return str(v)


def table1_grid(pub_rows, motifs, expo):
    """Table 1 as printed: one row per regulator and gene set, each motif with the printed exponent and ours."""
    listed = {f["name"]: f for f in motifs["values"]["fields"]}
    ex = {f["name"]: f for f in expo["values"]["fields"]}
    body = []
    for r in pub_rows:
        cells = []
        for motif, e in r["motifs"]:
            name = f"{r['tf'].capitalize()}, {PHASE[r['phase']]}: {motif}"
            there = listed[name]["observed"] == "listed"
            cls = "m" + ("" if ok(ex[name]) else " off") + ("" if there else " gone")
            cells.append(f'<span class="{cls}">{esc(motif)} {int(e)}<br><small>ours {ex[name]["observed"]}{"" if there else ", not listed"}</small></span>')
        body.append(f'<tr><th scope="row">{esc(r["tf"].capitalize())}</th><td>{esc(PHASE[r["phase"]])}</td><td>{"".join(cells)}</td></tr>')
    return ('<div class="table-wrap"><table class="cells" aria-label="Table 1"><thead><tr><th scope="col">ChIP TF</th><th scope="col">Gene set</th>'
            '<th scope="col">Motifs, with the exponent of the p-value</th></tr></thead><tbody>' + "".join(body) + "</tbody></table></div>")


def table2_grid(by):
    ex, fo, tf = (by[f"table2.{k}"]["values"]["fields"] for k in ("exponents", "found", "tfs"))
    body = []
    for e, f, t in zip(ex, fo, tf):
        phase, _, combo = e["name"].partition(": ")
        body.append(
            f'<tr><th scope="row">{esc(phase)}</th><td>{esc(combo)}</td>'
            f'<td class="num{"" if ok(e) else " off"}">{esc(e["expected"])}<br><small>{e["observed"]}</small></td>'
            f'<td class="{"" if ok(f) else "off"}">{esc(f["observed"])}</td>'
            f'<td class="{"" if ok(t) else "off"}">{esc(t["expected"])}<br><small>{esc(t["observed"])}</small></td></tr>')
    return ('<div class="table-wrap"><table class="cells" aria-label="Table 2"><thead><tr><th scope="col">Phase</th><th scope="col">Motif combination</th>'
            '<th scope="col">Exponent</th><th scope="col">In our search</th><th scope="col">Over-represented TFs</th></tr></thead><tbody>'
            + "".join(body) + "</tbody></table></div>")


def scatter(cells):
    """Printed exponent (x) against our log10 p (y) for every motif of Web Table A. A point inside the band has
    the printed exponent."""
    lo, hi = -95, -5
    W, H, L, B, T, R = 640, 420, 56, 44, 12, 12
    sx = lambda v: L + (v - lo) / (hi - lo) * (W - L - R)
    sy = lambda v: H - B - (v - lo) / (hi - lo) * (H - B - T)
    out = [f'<svg class="scatter" viewBox="0 0 {W} {H}" role="img" aria-label="Printed exponent against our p-value for the {len(cells)} motifs of Web Table A">']
    out.append(f'<polygon class="band" points="{sx(lo):.1f},{sy(lo):.1f} {sx(hi):.1f},{sy(hi):.1f} {sx(hi - 1):.1f},{sy(hi):.1f} {sx(lo):.1f},{sy(lo + 1):.1f}"/>')
    for t in range(-90, 0, 10):
        out.append(f'<line class="grid" x1="{sx(t):.1f}" y1="{sy(lo):.1f}" x2="{sx(t):.1f}" y2="{sy(hi):.1f}"/>')
        out.append(f'<line class="grid" x1="{sx(lo):.1f}" y1="{sy(t):.1f}" x2="{sx(hi):.1f}" y2="{sy(t):.1f}"/>')
        out.append(f'<text x="{sx(t):.1f}" y="{H - B + 16}" text-anchor="middle">{t}</text>')
        out.append(f'<text x="{L - 8}" y="{sy(t) + 4:.1f}" text-anchor="end">{t}</text>')
    out.append(f'<rect class="axis" x="{L}" y="{T}" width="{W - L - R}" height="{H - B - T}"/>')
    for c in cells:
        x, y = int(c["published_exponent"]) + 0.5, max(lo, c["log10p"])
        cls = "dot" if c["in_our_list"] else "miss"
        out.append(f'<circle class="{cls}" cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="3.2"/>')
    out.append(f'<text x="{(L + W - R) / 2:.0f}" y="{H - 8}" text-anchor="middle">printed exponent of the p-value</text>')
    out.append(f'<text transform="translate(14 {(T + H - B) / 2:.0f}) rotate(-90)" text-anchor="middle">our log10 p</text>')
    out.append("</svg>")
    return "".join(out)


def main(results, run, out):
    R = json.loads(Path(results).read_text())
    from build_results import facts_of, fill
    run = Path(run)
    sm = R["summary"]
    facts = {**facts_of(run), **{k: v for k, v in sm.items() if not isinstance(v, dict)}, "attempted": sm["items"] - sm["not_attempted"],
             "agree_total": sm.get("exact", 0) + sm.get("agrees", 0)}
    N = fill(json.loads((HERE.parent / "results_notes.json").read_text())["page"], facts)
    items = R["items"]
    by = {i["id"]: i for i in items}
    pub = json.load(open(run / "published_values.json"))
    an = json.load(open(run / "analysis.json"))

    def label_row(anchor, name, ids):
        v = worst([by[i]["verdict"] for i in ids])
        cls, word = STAMP.get(v, ("running", "Not attempted"))
        return f'<li><a href="#{anchor}"><span>{esc(name)}</span><span class="v" data-v="{cls}">{esc(word)}</span></a></li>'
    label = "<ol>" + "".join(label_row(a, k, ids) for a, k, ids in N["label_rows"]) + "</ol>"

    def station(sid, title, caption, verdict, body, note=""):
        return (f'<section class="station surface" id="{sid}" aria-labelledby="{sid}-head"><header class="station-head">'
                f'<h2 id="{sid}-head">{esc(title)}</h2><p class="caption">{esc(caption)}</p>{stamp(verdict) if verdict else ""}</header>'
                f'{body}{f"<p class=note>{esc(note)}</p>" if note else ""}</section>')

    t2 = worst([by[f"table2.{k}"]["verdict"] for k in ("found", "exponents", "tfs", "chip_tfs")])
    t1 = worst([by["table1.motifs"]["verdict"], by["table1.exponents"]["verdict"]])
    wa = worst([by["web.tableA.motifs"]["verdict"], by["web.tableA.exponents"]["verdict"]])
    stations = [
        station("table2", "Table 2", N["table2_caption"], t2, table2_grid(by), N["table2_note"]),
        station("table1", "Table 1", N["table1_caption"], t1, table1_grid(pub["table1"], by["table1.motifs"], by["table1.exponents"]), N["table1_note"]),
        station("pvalues", "Web Table A", N["scatter_caption"], wa, scatter(an["single"]["published_cells"]), N["scatter_note"]),
    ]

    rows = []
    for i in items:
        fields = ""
        if i["method"] == "values" and len(i["values"]["fields"]) <= 9:
            fields = "<ul class=fields>" + "".join(
                f"<li>{esc(f['name'])}: paper {esc(str(f['expected']))}, ours <strong>{esc(fmt(f['observed']))}</strong></li>"
                for f in i["values"]["fields"]) + "</ul>"
        cause = (i.get("cause") or {}).get("summary", "")
        basis = f' <small>({esc(i["basis"])})</small>' if i.get("basis") else ""
        rows.append(f"<tr><td>{esc(i['label'])}</td><td>{stamp(i['verdict'])}{basis}</td><td>{esc(measure(i))}{fields}</td><td>{esc(cause)}</td></tr>")
    crow = "".join(f"<tr><td>{esc(c['text'])}</td><td>{esc(c['where'])}</td><td>{esc({'holds': 'Holds', 'partly': 'Holds in part', 'fails': 'Fails'}[c['result']])}</td>"
                   f"<td>{esc(c['test'])}</td></tr>" for c in R["claims"])
    extra = (f'<section class="container after-bench" aria-labelledby="claims-head"><div class="station surface" id="claims">'
             f'<header class="station-head"><h2 id="claims-head">The paper\'s claims</h2><p class="caption">{esc(N["claims_caption"])}</p></header>'
             f'<div class="table-wrap"><table class="record dense"><thead><tr><th scope="col">Claim</th><th scope="col">Where</th>'
             f'<th scope="col">On our run</th><th scope="col">Test</th></tr></thead><tbody>{crow}</tbody></table></div></div></section>'
             f'<section class="container after-bench" aria-labelledby="items-head"><div class="station surface" id="items">'
             f'<header class="station-head"><h2 id="items-head">Every result</h2><p class="caption">{esc(N["items_caption"])}</p></header>'
             f'<div class="table-wrap"><table class="record dense"><thead><tr><th scope="col">Result</th><th scope="col">Verdict</th>'
             f'<th scope="col">Measure</th><th scope="col">Why</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
             f'<p class="note">{esc(N["claims_line"])}</p></div></section>')
    recovered = ('<section class="notes" aria-labelledby="back-head"><div class="container"><h2 id="back-head">What came back</h2><dl class="ledger">'
                 + "".join(f'<div class="row"><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in N["came_back"])
                 + '</dl></div></section><section class="buried" aria-labelledby="buried-head"><div class="container"><div class="plastic buried-band">'
                 '<h2 id="buried-head">What stayed buried</h2><ul>' + "".join(f"<li>{esc(x)}</li>" for x in N["buried"])
                 + f'</ul><p class="so">{esc(N["claims_line"])}</p></div></div></section>')
    matched = "".join(f'<div class="row"><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in N["matched"])

    page = (HERE / "page_template.html").read_text()
    page = page.replace('<link rel="stylesheet" href="../results.css">', '<link rel="stylesheet" href="../results.css">\n' + STYLE)
    for k, v in {"LEDE": esc(N["lede"]), "LABEL": label, "STATIONS": "".join(stations), "EXTRA": extra,
                 "RECOVERED": recovered, "MATCHED_INTRO": esc(N["matched_intro"]), "MATCHED": matched,
                 "CLOSING": esc(N["closing"])}.items():
        page = page.replace(f"<!--__{k}__-->", v)
    outp = Path(out) / "index.html"
    outp.parent.mkdir(parents=True, exist_ok=True)
    page = with_install_block(page)
    page = with_session(page, Path(__file__).resolve().parents[2], outp)
    outp.write_text(page)
    print(f"wrote {outp} ({len(page) // 1024} KB)", file=sys.stderr)


if __name__ == "__main__":
    main(*sys.argv[1:4])
