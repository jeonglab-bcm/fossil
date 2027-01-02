"""Build the results page from results.json, the renders and the published figures.

Usage: build_page.py RESULTS_JSON RUN_OUTPUT_DIR PUBLISHED_DIR OUT_DIR   (writes OUT_DIR/index.html)

Every verdict and number on the page is read from results.json (verdicts computed there by
check_results.py). Images are embedded, so the page works offline; it links ../results.css like the
site's other results pages.
"""
import base64
import html
import io
import json
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_results import field_status, verdict_of  # noqa: E402
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from session_page import with_session  # noqa: E402  the session card and session.html

esc = html.escape
STAMP = {"exact": ("agrees", "Exact"), "agrees": ("agrees", "Agrees"), "partly": ("partly", "Partly agrees"),
         "inconclusive": ("partly", "Inconclusive"), "differs": ("differs", "Differs")}
CAPTIONS = {
    "S1": "Fig. S1. AUC against the Tanimoto cutoff of the non-redundant drug sets, with and without the ligand measure.",
    "S6": "Fig. S6. AUC of INDI and of the naive predictor of each similarity measure (A to G).",
    "S7": "Fig. S7. ROC curves of INDI and of the best naive predictor, for CRDs and NCRDs.",
}
TABLES = [
    ("table1", "Table 1, cross validation on all drugs and on chemically dissimilar drugs",
     ["table1.all.crd", "table1.all.ncrd", "table1.dissimilar.crd", "table1.dissimilar.ncrd"],
     "Mean and standard deviation over 10 runs of 10-fold cross validation."),
    ("tableS1", "Table S1, each similarity measure alone", ["tableS1.crd", "tableS1.ncrd"],
     "AUC of the classifier given the features of one measure only."),
    ("tableS4", "Table S4, measures left out", ["tableS4.crd", "tableS4.ncrd"], "AUC without ATC and without the three target measures."),
    ("text-best", "Recall and precision at the best F1", ["text.best_f1.crd", "text.best_f1.ncrd"], "Results, Performance evaluation."),
    ("predictions", "The predictions", ["text.predictions.crd", "text.predictions.ncrd", "text.cross_type.crd", "text.cross_type.ncrd",
                                         "text.correlation.crd", "text.correlation.ncrd"],
     "Trained on all known interactions; every other pair of the 807 drugs scored."),
    ("supplement", "The paper's own tables, recounted", ["text.gold", "tableS2", "tableS3", "table2.percent", "tableS6.percent"],
     "Counted from the supplement's files, without our model."),
]
STYLE = """<style>
table.cells { border-collapse: collapse; font-family: var(--font-outlier); font-size: var(--text-xs); }
table.cells th, table.cells td { padding: 2px 8px; text-align: right; border-top: var(--rule-hair) solid var(--color-rule); }
table.cells th { font-weight: 500; color: var(--color-muted); }
table.cells th[scope=row] { text-align: left; }
table.cells td.off { background: var(--color-paper-3); font-weight: 500; }
.cellgrid { display: grid; gap: var(--space-lg); }
</style>"""


def b64(path, scale=1):
    buf = io.BytesIO()
    im = Image.open(path).convert("RGB")
    if scale != 1:
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(), im.size


def stamp(v):
    if v == "not_attempted":
        return '<span class="stamp" data-v="running">Not attempted</span>'
    cls, word = STAMP[v]
    return f'<span class="stamp" data-v="{cls}">{esc(word)}</span>'


def worst(vs):
    order = ["differs", "inconclusive", "partly", "agrees", "exact"]
    vs = [v for v in vs if v in order]
    return min(vs, key=order.index) if vs else "not_attempted"


def ok(it, f):
    """Inside the printed digits, or inside the spread of our own runs."""
    return field_status(f, it["values"].get("tolerance"), "?", []) != "miss"


def measure(it):
    """The measure check_results.py computes with the verdict."""
    return verdict_of(it, [])[1]


def fmt(v, like=None):
    """Our value with one more digit than the paper printed."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, int):
        return f"{v:,}"
    if isinstance(like, str):
        try:
            float(like)
            if "e" in like.lower():
                return f"{v:.1e}"
            return f"{v:,.{(len(like.split('.')[1]) if '.' in like else 0) + 1}f}"
        except ValueError:
            pass
    return f"{v:.4g}"


def cause_of(it):
    return (it.get("cause") or {}).get("summary", "")


def cells(its):
    rows = []
    for it in its:
        short = it["label"].split(", ")[-1] if len(its) > 1 else ""
        for f in it["values"]["fields"]:
            name = f"{short}: {f['name']}" if short and not f["name"].startswith(("CRDs", "NCRDs")) else f["name"]
            rows.append(f'<tr><th scope="row">{esc(name)}</th><td>{esc(str(f["expected"]))}</td>'
                        f'<td class="{"" if ok(it, f) else "off"}">{esc(fmt(f["observed"], f["expected"]))}</td></tr>')
    return ('<div class="table-wrap"><table class="cells"><thead><tr><th scope="col"></th><th scope="col">Paper</th>'
            f'<th scope="col">Ours</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def table_station(sid, title, its, caption):
    v = worst([i["verdict"] for i in its])
    h = sum(ok(i, f) for i in its for f in i["values"]["fields"])
    n = sum(len(i["values"]["fields"]) for i in its)
    notes = " ".join(dict.fromkeys(cause_of(i) for i in its if cause_of(i)))
    return (f'<section class="station surface" id="{sid}" aria-labelledby="{sid}-head"><header class="station-head">'
            f'<h2 id="{sid}-head">{esc(title)}</h2><p class="caption">{esc(caption)} Shaded where ours is outside the printed '
            f'digits and the spread of our runs. {h} of {n} values inside.</p>{stamp(v)}</header>{cells(its)}'
            f'<div class="station-foot"><p class="note">{esc(notes)}</p></div></section>')


def claims_line(R):
    """One line on the paper's claims, from the results of results.json."""
    c = {x["id"]: x["result"] for x in R["claims"]}
    by = {i["id"]: i for i in R["items"]}
    f = {t: by[f"table1.all.{t}"]["values"]["fields"][1] for t in ("crd", "ncrd")}
    word = {"holds": "holds", "partly": "holds in part", "fails": "does not hold"}
    crd = (f"The CRD claim holds: ours is {f['crd']['observed']:.4f} (paper {f['crd']['expected']})." if c["c2"] == "holds" else
           f"The CRD claim does not hold in our run, {f['crd']['observed']:.4f} (paper {f['crd']['expected']}), but the run cannot test it: "
           f"the CRD matrix of the supplement does not behave like a matrix in the drug order of its similarity matrices.")
    return (f"The NCRD claim {word[c['c1']]}: our cross-validation AUC is {f['ncrd']['observed']:.4f} (paper {f['ncrd']['expected']}). {crd} "
            f"Of the other three claims, on single measures, on chemically dissimilar drugs and on the naive predictor, "
            f"{sum(c[k] == 'holds' for k in ('c3', 'c4', 'c5'))} hold in our run; for CRDs they rest on the same matrix.")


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


def main(results, run, pub, out):
    R = json.loads(Path(results).read_text())
    run, pub = Path(run), Path(pub)
    sm = R["summary"]
    items = R["items"]
    by = {i["id"]: i for i in items}

    lede = (f"The authors' code was never released. We rebuilt the method from the paper and reran it on the paper's own "
            f"supplement: seven similarity matrices and the known interactions of 807 drugs. Of {sm['items']} results, "
            f"{sm['exact']} came back exact, {sm['agrees']} agree, {sm['partly']} partly, {sm['differs']} differ and "
            f"{sm['not_attempted']} were not attempted.")
    rows = [(f"fig-{n}", f"Fig. {n}", [f"fig{n}.crd", f"fig{n}.ncrd"]) for n in CAPTIONS] + [(sid, t.split(",")[0], ids) for sid, t, ids, _ in TABLES]

    def label_row(anchor, name, ids):
        cls, word = STAMP.get(worst([by[i]["verdict"] for i in ids]), ("running", "Not attempted"))
        return f'<li><a href="#{anchor}"><span>{esc(name)}</span><span class="v" data-v="{cls}">{esc(word)}</span></a></li>'
    label = "<ol>" + "".join(label_row(*r) for r in rows) + "</ol>"

    stations, figjs = [], []
    for n in CAPTIONS:
        its = [by[f"fig{n}.crd"], by[f"fig{n}.ncrd"]]
        v = worst([i["verdict"] for i in its])
        psrc, (w, h) = b64(pub / f"fig{n}.png", 0.5)
        osrc, _ = b64(run / f"fig{n}_ours.png", 0.5)
        stats = "".join(f"<div><dt>{esc(i['label'].split(', ')[-1])}</dt><dd>{esc(measure(i))}, {esc(STAMP[i['verdict']][1])}</dd></div>" for i in its)
        note = " ".join(dict.fromkeys(cause_of(i) for i in its if cause_of(i))) or "Every value read off the published picture came back."
        stations.append(
            f'<section class="station surface" id="fig-{n}" aria-labelledby="fig-{n}-head">'
            f'<header class="station-head"><h2 id="fig-{n}-head">Fig. {n}</h2><p class="caption">{esc(CAPTIONS[n])}</p>{stamp(v)}</header>'
            f'<div class="stage"><div class="pair">'
            f'<figure class="plate"><figcaption>Published</figcaption><img src="{psrc}" alt="Figure {n} as published" width="{w}" height="{h}"></figure>'
            f'<figure class="plate"><figcaption>Our run</figcaption><img src="{osrc}" alt="Figure {n} drawn from our run" width="{w}" height="{h}"></figure>'
            f'</div></div><div class="station-foot"><dl class="dose">{stats}</dl><p class="note">{esc(note)}</p></div></section>')
        figjs.append({"id": n, "w": w, "h": h})

    grids = [table_station(sid, title, [by[i] for i in ids], cap) for sid, title, ids, cap in TABLES]
    tables = (f'<section class="container after-bench" aria-labelledby="tables-head" id="tables"><h2 id="tables-head">The tables</h2>'
              f'<div class="cellgrid">{"".join(grids)}</div></section>')

    trs = []
    for i in items:
        fields = ""
        if i["method"] == "values" and len(i["values"]["fields"]) <= 8:
            fields = "<ul class=fields>" + "".join(
                f"<li>{esc(f['name'])}: paper {esc(str(f['expected']))}, ours <strong>{esc(fmt(f['observed'], f['expected']))}</strong></li>"
                for f in i["values"]["fields"]) + "</ul>"
        trs.append(f"<tr><td>{esc(i['label'])}</td><td>{stamp(i['verdict'])}</td><td>{esc(measure(i))}{fields}</td>"
                   f"<td>{esc(cause_of(i))}</td></tr>")
    line = claims_line(R)
    claim_rows = "".join(f"<li>{esc(c['text'])}: <strong>{esc(c['result'])}</strong> ({esc(c['test'])}).</li>" for c in R["claims"])
    extra = (tables + f'<section class="container after-bench" aria-labelledby="items-head"><div class="station surface" id="items">'
             f'<header class="station-head"><h2 id="items-head">Every result</h2><p class="caption">Each figure, table and claim of the paper, '
             f'with the verdict results.json computes from the numbers.</p></header>'
             f'<div class="table-wrap"><table class="record dense"><thead><tr><th scope="col">Result</th><th scope="col">Verdict</th>'
             f'<th scope="col">Measure</th><th scope="col">Why</th></tr></thead><tbody>{"".join(trs)}</tbody></table></div>'
             f'<p class="note">{esc(line)}</p><ul class="fields">{claim_rows}</ul></div></section>')

    good = [i for i in items if i["verdict"] in ("exact", "agrees")]
    bad = [i for i in items if i["verdict"] in ("partly", "differs", "inconclusive")]
    recovered = ('<section class="notes" aria-labelledby="back-head"><div class="container"><h2 id="back-head">What came back</h2><dl class="ledger">'
                 + "".join(f'<div class="row"><dt>{esc(i["label"])}</dt><dd>{esc(measure(i))}</dd></div>' for i in good)
                 + '</dl></div></section><section class="buried" aria-labelledby="buried-head"><div class="container"><div class="plastic buried-band">'
                 '<h2 id="buried-head">What stayed buried</h2><ul>'
                 + "".join(f"<li>{esc(i['label'])}: {esc(measure(i))}.</li>" for i in bad)
                 + f'</ul><p class="so">{esc(line)}</p></div></div></section>')
    matched = "".join(f'<div class="row"><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in (
        ("Data", "The paper's Supplementary File S1 (CC BY-NC-SA 3.0): seven drug-drug similarity matrices and the CRD and NCRD interaction matrices of 807 drugs, under blinded IDs. The NCRD matrix behaves as a matrix in the drug order of the similarity matrices; the CRD matrix does not. The potential CYP-related interactions (PCRDs) are not in it."),
        ("Method", "indi-ddi, rebuilt from the paper's Methods: 49 features per drug pair, a logistic regression, 10 runs of 10-fold cross validation against random negative pairs."),
        ("Figures", "Figs S1, S6 and S7 are pictures in the supplement's PDF. Their values are read off the pixels with a map fitted to the tick marks, and ours are drawn on the same frames."),
    ))

    page = (HERE / "page_template.html").read_text()
    page = page.replace('<link rel="stylesheet" href="../results.css">', '<link rel="stylesheet" href="../results.css">\n' + STYLE)
    ncrd = by["table1.all.ncrd"]["verdict"] in ("exact", "agrees")
    for k, v in {"LEDE": esc(lede), "LABEL": label, "STATIONS": "".join(stations), "EXTRA": extra,
                 "RECOVERED": recovered, "MATCHED_INTRO": esc("What the reproduction stands on."), "MATCHED": matched,
                 "CLOSING": esc("The NCRD benchmark came back. The CRD benchmark did not." if ncrd else "The benchmark did not come back.")}.items():
        page = page.replace(f"<!--__{k}__-->", v)
    page = page.replace("/*__FIGS__*/[]", json.dumps(figjs))
    page = with_install_block(page)
    outp = Path(out) / "index.html"
    outp.parent.mkdir(parents=True, exist_ok=True)
    page = with_session(page, HERE.parents[1], outp)
    outp.write_text(page)
    print(f"wrote {outp} ({len(page) // 1024} KB)", file=sys.stderr)


if __name__ == "__main__":
    main(*sys.argv[1:5])
