"""Build the results page from results.json, the renders and the published figures.

usage: build_page.py RESULTS_JSON FIGURES_DIR PUBLISHED_DIR OUT_HTML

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
CLAIM = {"holds": ("agrees", "Holds"), "partly": ("partly", "Holds in part"), "fails": ("differs", "Fails")}
# station key -> (item, picture name)
FIGS = {"1a": ("fig1.a", "fig1a"), "1b": ("fig1.b", "fig1b"), "1c": ("fig1.c", "fig1c"), "2": ("fig2", "fig2"),
        "3a": ("fig3.a", "fig3a"), "3b": ("fig3.b", "fig3b"),
        "4a": ("fig4.a", "fig4a"), "4b": ("fig4.b", "fig4b"), "4c": ("fig4.c", "fig4c"),
        "6a25": ("fig6.a.g25", "fig6a25"), "6a15": ("fig6.a.g15", "fig6a15"), "6a05": ("fig6.a.g05", "fig6a05"),
        "6b25": ("fig6.b.g25", "fig6b25"), "6b15": ("fig6.b.g15", "fig6b15"), "6b05": ("fig6.b.g05", "fig6b05")}


def b64(path):
    buf = io.BytesIO()
    im = Image.open(path).convert("RGB")
    if im.width > 1400:
        im = im.resize((1400, round(im.height * 1400 / im.width)), Image.LANCZOS)
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(), im.size


def stamp(v, table=STAMP):
    if v == "not_attempted":
        return '<span class="stamp" data-v="running">Not attempted</span>'
    cls, word = table[v]
    return f'<span class="stamp" data-v="{cls}">{esc(word)}</span>'


def measure(it):
    from check_results import field_matches
    if it["method"] == "values":
        f = it["values"]["fields"]
        hits = sum(field_matches(x, it["values"].get("tolerance")) for x in f)
        return f"{hits} of {len(f)} values"
    if it["method"] == "pixels":
        p = it["pixels"]
        s = min(p["published_near_ours"], p["ours_near_published"])
        best = max(c["score"] for c in p["controls"])
        return f"{100 * s:.1f}% within {p['tolerance_px']:g} px; best control {100 * best:.1f}%; pass mark {100 * p['threshold']:.1f}%"
    if it["method"] == "check":
        return it["check"]["detail"]
    return ""


def fmt(v):
    return f"{v:g}" if isinstance(v, float) else str(v)


def main(results, figs, pub, out):
    sys.path.insert(0, str(HERE))
    R = json.loads(Path(results).read_text())
    N = json.loads((HERE.parent / "results_notes.json").read_text())["page"]
    items = R["items"]
    by = {i["id"]: i for i in items}
    sm = R["summary"]
    cs = sm.get("claims", {})

    lede = N["lede"].format(**{k: v for k, v in sm.items() if k != "claims"}, attempted=sm["items"] - sm["not_attempted"],
                            claims_hold=cs.get("holds", 0), claims_partly=cs.get("partly", 0),
                            claims_fail=cs.get("fails", 0), claims=len(R.get("claims", [])))
    label = "".join(
        f'<a class="label-row" href="#{a}"><span>{esc(k)}</span><span>{esc(", ".join(dict.fromkeys(STAMP.get(by[i]["verdict"], ("", "Not attempted"))[1] for i in ids)))}</span></a>'
        for a, k, ids in N["label_rows"])

    stations, figjs = [], []
    for n, (iid, pic) in FIGS.items():
        it = by[iid]
        if it["method"] == "none":
            continue
        psrc, (w, h) = b64(Path(pub) / f"{pic}.png")
        osrc, _ = b64(Path(figs) / f"{pic}_ours.png")
        cause = (it.get("cause") or {}).get("summary", "")
        basis = it.get("basis", "")
        stats = f"<div><dt>{esc(it['label'])}</dt><dd>{esc(measure(it))}</dd></div>"
        if basis:
            stats += f"<div><dt>Verdict from</dt><dd>{esc(basis)}</dd></div>"
        stations.append(
            f'<section class="station surface" id="fig-{n}" aria-labelledby="fig-{n}-head">'
            f'<header class="station-head"><h2 id="fig-{n}-head">{esc(it["label"])}</h2><p class="caption">{esc(N["captions"][n])}</p>{stamp(it["verdict"])}</header>'
            f'<div class="stage"><div class="pair">'
            f'<figure class="plate"><figcaption>Published</figcaption><img src="{psrc}" alt="{esc(it["label"])} as published" width="{w}" height="{h}"></figure>'
            f'<figure class="plate"><figcaption>Our run, drawn on the published panel</figcaption><img src="{osrc}" alt="{esc(it["label"])} with our run drawn in place of the published data" width="{w}" height="{h}"></figure>'
            f'</div></div><div class="station-foot"><dl class="dose">{stats}</dl><p class="note">{esc(cause)}</p></div></section>')
        figjs.append({"id": n, "w": w, "h": h})

    rows = []
    for i in items:
        fields = ""
        if i["method"] == "values" and len(i["values"]["fields"]) <= 16:
            fields = "<ul class=fields>" + "".join(
                f"<li>{esc(f['name'])}: paper {esc(fmt(f['expected']))}, ours <strong>{esc(fmt(f['observed']))}</strong></li>"
                for f in i["values"]["fields"]) + "</ul>"
        cause = (i.get("cause") or {}).get("summary", "")
        if i.get("basis"):
            cause = (cause + " " if cause else "") + "Verdict from: " + i["basis"] + "."
        rows.append(f"<tr><td>{esc(i['label'])}</td><td>{stamp(i['verdict'])}</td><td>{esc(measure(i))}{fields}</td><td>{esc(cause)}</td></tr>")
    crow = "".join(
        f"<tr><td>{esc(c['text'])}</td><td>{stamp(c['result'], CLAIM)}</td><td>{esc(c['test'])}</td><td>{esc(c['detail'])}</td></tr>"
        for c in R.get("claims", []))
    rest = {}
    for c in R.get("claims", []):
        for iid in c["items"]:
            rest.setdefault(iid, []).append(c["result"])
    review = [i["label"] for i in items
              if i["verdict"] in ("partly", "inconclusive", "differs") and (i.get("cause") or {}).get("status") == "open"
              and rest.get(i["id"]) and all(r == "holds" for r in rest[i["id"]])]
    extra = (f'<section class="container after-bench" aria-labelledby="claims-head"><div class="station surface" id="claims">'
             f'<header class="station-head"><h2 id="claims-head">The paper\'s claims</h2><p class="caption">{esc(N["claims_caption"])}</p></header>'
             f'<div class="table-wrap"><table class="record dense"><thead><tr><th scope="col">Claim</th><th scope="col">On our run</th>'
             f'<th scope="col">Test</th><th scope="col">Numbers</th></tr></thead><tbody>{crow}</tbody></table></div>'
             f'<p class="note">{esc(N["claims_line"])}</p></div></section>'
             f'<section class="container after-bench" aria-labelledby="items-head"><div class="station surface" id="items">'
             f'<header class="station-head"><h2 id="items-head">Every result</h2><p class="caption">{esc(N["items_caption"])}</p></header>'
             f'<div class="table-wrap"><table class="record dense"><thead><tr><th scope="col">Result</th><th scope="col">Verdict</th>'
             f'<th scope="col">Measure</th><th scope="col">Why</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
             + (f'<p class="note">For a person to decide: {esc(", ".join(review))}. Their claims hold while the cause of the gap is open.</p>' if review else "")
             + '</div></section>')

    recovered = ('<section class="notes" aria-labelledby="back-head"><div class="container"><h2 id="back-head">What came back</h2><dl class="ledger">'
                 + "".join(f'<div class="row"><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in N["came_back"])
                 + '</dl></div></section><section class="buried" aria-labelledby="buried-head"><div class="container"><div class="plastic buried-band">'
                 '<h2 id="buried-head">What stayed buried</h2><ul>' + "".join(f"<li>{esc(x)}</li>" for x in N["buried"])
                 + f'</ul><p class="so">{esc(N["claims_line"])}</p></div></div></section>')
    matched = "".join(f'<div class="row"><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in N["matched"])

    page = (HERE / "page_template.html").read_text()
    for k, v in {"LEDE": esc(lede), "LABEL": label, "STATIONS": "".join(stations), "EXTRA": extra,
                 "RECOVERED": recovered, "MATCHED_INTRO": esc(N["matched_intro"]), "MATCHED": matched,
                 "CLOSING": esc(N["closing"])}.items():
        page = page.replace(f"<!--__{k}__-->", v)
    page = page.replace("/*__FIGS__*/[]", json.dumps(figjs))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(page)
    print(f"wrote {out} ({len(page) // 1024} KB)")


if __name__ == "__main__":
    main(*sys.argv[1:5])
