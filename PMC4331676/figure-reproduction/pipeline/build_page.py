"""Build the results page from results.json, the renders and the published figures.

usage: build_page.py RESULTS_JSON RUN_DIR FIGURES_DIR PUBLISHED_DIR OUT_HTML

Every verdict on the page is read from results.json (computed there by check_results.py); prose
that is not a number comes from results_notes.json ("page"). Images are embedded, so the page
works offline; it links ../results.css like the site's other results pages.
"""
import base64
import html
import io
import json
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
esc = html.escape
STAMP = {"exact": ("agrees", "Exact"), "agrees": ("agrees", "Agrees"), "partly": ("partly", "Partly agrees"),
         "inconclusive": ("partly", "Inconclusive"), "differs": ("differs", "Differs")}
FIGS = {"1": "fig1", "2": "fig2.", "3": "fig3.", "4": "fig4.", "5": "fig5."}
CAPTIONS = {
    "1": "Fig. 1. ACC (black) and MCC (red) of SVM-PSSM-DT against the largest lag LG, 5-fold cross validation on the benchmark.",
    "2": "Fig. 2. (A) Discriminant weight of the 400 amino-acid pairs; (B) weight of the top four pairs at each lag; a hollow triangle marks a weight of ours below zero, which the published axis cannot show. Our weights are in arbitrary units: the largest pair weight is drawn as the colour bar's 150 and the tallest bar at the tallest published bar. (C) Our occurrences of the four pairs on the published sequence track of 1AKH chain A; a hollow box is more than 4.5 Å from the DNA. Panel D is the published one, greyed out and not redrawn.",
    "3": "Fig. 3. ROC curves of five PSSM encodings, jackknife on the benchmark.",
    "4": "Fig. 4. ROC curves of the predictors, jackknife on the benchmark. Our DNAbinder curves are the AvePscore curves of Fig. 3; iDNA-Prot is rebuilt from Lin et al. 2011; DNA-Prot was not rebuilt.",
    "5": "Fig. 5. ROC curves on PDB186. DBPPred, DNABIND and DNAbinder from the outputs Lou et al. published; PSSM-DT from our model; iDNA-Prot rebuilt from Lin et al. 2011; DNA-Prot was not rebuilt.",
}


def b64(path):
    buf = io.BytesIO()
    im = Image.open(path).convert("RGB")
    if im.width > 2000:
        im = im.resize((2000, round(im.height * 2000 / im.width)), Image.LANCZOS)
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(), im.size


def stamp(v, small=""):
    if v == "not_attempted":
        return '<span class="stamp" data-v="running">Not attempted</span>'
    cls, word = STAMP[v]
    return f'<span class="stamp" data-v="{cls}">{esc(word)}' + (f"<small>{esc(small)}</small>" if small else "") + "</span>"


def reviewed(its):
    """'on review' when a reviewer set the verdict of any of these items (their review block)."""
    return "on review" if any((i.get("review") or {}).get("verdict") == i.get("verdict") for i in its) else ""


def worst(vs):
    order = ["differs", "inconclusive", "partly", "agrees", "exact"]
    vs = [v for v in vs if v in order]
    return min(vs, key=order.index) if vs else "not_attempted"


def measure(it):
    """The measure exactly as check_results.py words it (the README and the pull request use the same
    string): fields counted, paper errors named, and what a reviewer changed."""
    from check_results import verdict_of
    if it["method"] not in ("values", "pixels"):
        return ""
    computed, m = verdict_of(json.loads(json.dumps(it)), [])
    r = it.get("review") or {}
    if r.get("verdict") == it.get("verdict") and r:
        m += f"; computed {computed.replace('_', ' ')}, reviewer {r['verdict']}"
    return m


def paper_errors(it):
    return {e["field"] for e in it.get("values", {}).get("exceptions", []) if e.get("category") == "paper_error"}


def fmt(v):
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


def main(results, run, figs, pub, out):
    sys.path.insert(0, str(HERE))
    R = json.loads(Path(results).read_text())
    N = json.loads((HERE.parent / "results_notes.json").read_text())["page"]
    items = R["items"]
    by = {i["id"]: i for i in items}
    sm = R["summary"]

    lede = N["lede"].format(**sm, attempted=sm["items"] - sm["not_attempted"])
    label = "".join(
        f'<a class="label-row" href="#{a}"><span>{esc(k)}</span><span>{esc(STAMP.get(worst([by[i]["verdict"] for i in ids]), ("", "Not attempted"))[1])}</span></a>'
        for a, k, ids in N["label_rows"])

    stations, figjs = [], []
    for n, prefix in FIGS.items():
        its = [i for i in items if (i["id"] == prefix or (prefix.endswith(".") and i["id"].startswith(prefix)))
               and i["method"] in ("pixels", "values")]
        if not its:
            continue
        v = worst([i["verdict"] for i in its])
        psrc, (w, h) = b64(Path(pub) / f"fig{n}.png")
        osrc, _ = b64(Path(figs) / f"fig{n}_ours.png")
        stats = "".join(f"<div><dt>{esc(i['label'])}</dt><dd>{esc(measure(i))} · {esc(STAMP[i['verdict']][1] if i['verdict'] in STAMP else '')}</dd></div>"
                        .replace(" · ", ", ") for i in its)
        causes = []
        for i in its:
            c = (i.get("cause") or {}).get("summary")
            if c and c not in causes:
                causes.append(c)
        note = " ".join(causes)
        stations.append(
            f'<section class="station surface" id="fig-{n}" aria-labelledby="fig-{n}-head">'
            f'<header class="station-head"><h2 id="fig-{n}-head">Fig. {n}</h2><p class="caption">{esc(CAPTIONS[n])}</p>{stamp(v, reviewed(its))}</header>'
            f'<div class="stage"><div class="pair">'
            f'<figure class="plate"><figcaption>Published</figcaption><img src="{psrc}" alt="Figure {n} as published" width="{w}" height="{h}"></figure>'
            f'<figure class="plate"><figcaption>Our run</figcaption><img src="{osrc}" alt="Figure {n} redrawn from our run" width="{w}" height="{h}"></figure>'
            f'</div></div><div class="station-foot"><dl class="dose">{stats}</dl><p class="note">{esc(note)}</p></div></section>')
        figjs.append({"id": n, "w": w, "h": h})

    rows = []
    for i in items:
        fields = ""
        if i["method"] == "values":
            exc = paper_errors(i)
            fields = "<ul class=fields>" + "".join(
                f"<li>{esc(f['name'])}: paper {esc(fmt(f['expected']))}, ours <strong>{esc(fmt(f['observed']))}</strong>"
                + (" (paper error, not counted)" if f["name"] in exc else "") + "</li>"
                for f in i["values"]["fields"]) + "</ul>"
        cause = (i.get("cause") or {}).get("summary", "")
        how = measure(i) or (i.get("check") or {}).get("detail", "")
        rows.append(f"<tr><td>{esc(i['label'])}</td><td>{stamp(i['verdict'], reviewed([i]))}</td><td>{esc(how)}{fields}</td><td>{esc(cause)}</td></tr>")
    extra = (f'<section class="container after-bench" aria-labelledby="items-head"><div class="station surface" id="items">'
             f'<header class="station-head"><h2 id="items-head">Every result</h2><p class="caption">{esc(N["items_caption"])}</p></header>'
             f'<div class="table-wrap"><table class="record dense"><thead><tr><th scope="col">Result</th><th scope="col">Verdict</th>'
             f'<th scope="col">Measure</th><th scope="col">Why</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
             f'<p class="note">{esc(N["claims_line"])}</p>'
             + (f'<h3>The paper\'s conclusions</h3><div class="table-wrap"><table class="record dense"><thead><tr><th scope="col">Conclusion</th>'
                f'<th scope="col">Where</th><th scope="col">Test on our run</th><th scope="col">Result</th></tr></thead><tbody>'
                + "".join(f"<tr><td>{esc(c['text'])}</td><td>{esc(c['where'])}</td><td>{esc(c['test'])}</td><td>{esc(c['result'] + ('. ' + c['detail'] if c.get('detail') else ''))}</td></tr>"
                          for c in R.get("claims", []))
                + '</tbody></table></div>' if R.get("claims") else "")
             + '</div></section>')

    recovered = ('<section class="notes" aria-labelledby="back-head"><div class="container"><h2 id="back-head">What came back</h2><dl class="ledger">'
                 + "".join(f'<div class="row"><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in N["came_back"])
                 + '</dl>'
                 + ('<h3>Close, not matched</h3><dl class="ledger">'
                    + "".join(f'<div class="row"><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in N["close"]) + '</dl>'
                    if N.get("close") else "")
                 + '</div></section><section class="buried" aria-labelledby="buried-head"><div class="container"><div class="plastic buried-band">'
                 '<h2 id="buried-head">What stayed buried</h2><ul>' + "".join(f"<li>{esc(x)}</li>" for x in N["buried"])
                 + f'</ul><p class="so">{esc(N["claims_line"])}</p></div></div></section>')
    matched = "".join(f'<div class="row"><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in N["matched"])

    page = (HERE / "page_template.html").read_text()
    for k, v in {"LEDE": esc(lede), "LABEL": label, "STATIONS": "".join(stations), "EXTRA": extra,
                 "RECOVERED": recovered, "MATCHED_HEAD": esc(N["matched_head"]), "MATCHED_INTRO": esc(N["matched_intro"]),
                 "MATCHED": matched,
                 "CLOSING": esc(N["closing"])}.items():
        page = page.replace(f"<!--__{k}__-->", v)
    page = page.replace("/*__FIGS__*/[]", json.dumps(figjs))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(page)
    print(f"wrote {out} ({len(page) // 1024} KB)")


if __name__ == "__main__":
    main(*sys.argv[1:6])
