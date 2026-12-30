"""Read the published values from the article text and the archived supplementary website.

Usage: extract_published.py PAPER_TXT WAYBACK_DIR OUT_DIR [--check COMMITTED_DIR]
       extract_published.py PAPER_TXT - OUT_DIR [--check COMMITTED_DIR]     the article alone

PAPER_TXT is PMC's text copy of the article (PMC507881.1.txt). WAYBACK_DIR holds the Wayback Machine's 2004-2005
captures of http://rulai.cshl.org/kato/S00/ (fetch_inputs.sh --wayback), with the site's own folder layout.
Writes OUT_DIR/gene_sets.json (the paper's gene lists) and OUT_DIR/published_values.json:

  table1       Table 1 of the paper: per regulator and gene set, the motifs and the exponents of their p-values
  web_table_a  Web Table A of the website: the same for all 21 regulators, up to ten motifs
  table2       Table 2, from pipeline/published_table2.json, each token checked against the article text
  spreadsheet  Methods/Arranges/forArrange00.xls: the authors' list of combinations before Table 2 was arranged,
               with a p-value, an ASD score, the component motifs and the over-represented TFs
  targets      Results/Target/*.htm: the genes with each combination of Table 2
  text         numbers printed in the running text

With --check, fails when the result differs from the committed copies.
"""
import json
import re
import sys
from pathlib import Path

import xlrd

from datasets import ORF_RE, PHASE_FILE, html_text

PHASES = {"All", "G1", "S", "SG2", "G2M", "MG1"}
MOTIF = re.compile(r"([ACGT]+) \((-\d+)\)\*?")
TARGET_PAGES = {
    "g1_acgcgt": ("G1", ["ACGCGT"]), "g1_aaacgcg": ("G1", ["AAACGCG"]), "g1_acgcga_cgcgaa": ("G1", ["ACGCGA", "CGCGAA"]),
    "g1_cgcgtc_tgaaac": ("G1", ["CGCGTC", "TGAAAC"]), "s_cgcgaaAa_taaacaa": ("S", ["CGCGAAA", "TAAACAA"]),
    "sg2_ataaacaa": ("SG2", ["ATAAACAA"]), "g2m_gtaaaca_ttaggaa": ("G2M", ["GTAAACA", "TTAGGAA"]),
    "mg1_ttaggaaa": ("MG1", ["TTAGGAAA"]), "mg1_tgaaacaAa_ccagca": ("MG1", ["TGAAACAA", "CCAGCA"]),
    "mg1_aaacgc_ataatta": ("MG1", ["AAACGC", "ATAATTA"]),
}


def table1(lines):
    i = next(k for k, l in enumerate(lines) if l.startswith("ChIP TF\tPhase"))
    rows = []
    for l in lines[i + 1:]:
        if l.startswith("Over-represented motifs"):
            break
        f = l.split("\t")
        if not f[0].strip():
            continue
        ms = [[m.group(1), m.group(2)] for c in f[2:7] for m in [MOTIF.fullmatch(c.strip())] if m]
        if ms:
            rows.append({"tf": f[0].strip(), "phase": f[1].strip(), "motifs": ms})
    return rows


def web_table_a(page):
    t = [x.strip() for x in html_text(page).replace("\t", "\n").split("\n") if x.strip()]
    rows, i = [], 0
    while i < len(t) - 1:
        if re.fullmatch(r"[A-Z0-9]+", t[i]) and t[i + 1] in PHASES:
            r = {"tf": t[i], "phase": t[i + 1], "motifs": []}
            i += 2
            while i < len(t) and (m := MOTIF.fullmatch(t[i])):
                r["motifs"].append([m.group(1), m.group(2)])
                i += 1
            rows.append(r)
        else:
            i += 1
    return rows


def spreadsheet(path):
    s = xlrd.open_workbook(path).sheet_by_index(0)
    rows = [[c.value if isinstance(c.value, float) else str(c.value).strip() for c in s.row(r)] for r in range(s.nrows)]
    out, phase, group, cur = [], None, None, None
    for r in rows[7:]:
        r = r + [""] * (13 - len(r))
        if r[3] in PHASES and r[0] == "" and r[1] == "" and r[4] == "":
            phase = r[3]
            continue
        if isinstance(r[0], str) and r[0]:
            group = r[0]
        if r[1] != "":
            cur = {"phase": phase, "group": group, "p_one_sided": float(r[1]), "asd": float(r[2]), "motifs": [], "chip_tfs": {}, "over_tfs": []}
            out.append(cur)
        if r[3] == "Promoter":
            cur["over_tfs"] = [x for x in r[4:] if x]
        elif r[3]:
            cur["motifs"].append(r[3])
            cur["chip_tfs"][r[3]] = sorted({x.split(" (")[0] for x in r[4:] if x})
    return out


def table2(lines, transcribed):
    i = next(k for k, l in enumerate(lines) if l.startswith("Phase\tMotif combinations"))
    block = "\n".join(lines[i:i + 22])
    rows = json.load(open(transcribed))["rows"]
    for r in rows:
        need = [f"({r['exponent']})"] + [m for v in r["variants"] for m in v if m in block or "[" not in r["label"]]
        need += [t.capitalize() for t in r["over_tfs"]] + list(r["components"])
        for token in need:
            if token not in block:
                sys.exit(f"Table 2 transcription: {token!r} of row {r['label']!r} is not in the article's Table 2")
    return rows


def text_numbers(txt):
    def grab(pattern, name):
        m = re.search(pattern, txt)
        if not m:
            sys.exit(f"article text: {name} not found")
        return m.group(1)
    return {
        "tfs_with_motifs": grab(r"Only (\d+) of the 113 TFs had over-represented motifs", "the number of TFs with motifs"),
        "regulators": grab(r"applied our method \(Figure 1\) to (\d+) transcription factors", "the number of regulators"),
        "promoters": grab(r"Among ([\d,]+) nonredundant promoter sequences", "the number of promoters").replace(",", ""),
        "fkh2_p": grab(r"p-value \((5 × 10-7)\) of Fkh2", "the Fkh2 p-value"),
        "fkh1_p": grab(r"than that \((4 × 10-3)\) of Fkh1", "the Fkh1 p-value"),
        "cgcgtc_tfs": grab(r"CGCGTC, which is associated with as many as (\w+) TFs", "the number of TFs with CGCGTC"),
        "horak_targets": grab(r"Horak et al. defined (\d+) targets", "Horak's targets"),
        "pramila_targets": grab(r"Pramila et al. defined (\d+) targets", "Pramila's targets"),
        "yox1_overlap": grab(r"Only (\w+) of these targets overlapped", "the overlap"),
        "yox1_expected_overlap": grab(r"random genes is an overlap of ([\d.]*\d)", "the expected overlap"),
        "s_phase_tf_p": grab(r"but not Hir1 \(p-value <(10-3)\)", "the S-phase threshold"),
    }


def main():
    paper, out = Path(sys.argv[1]), Path(sys.argv[3])
    txt = paper.read_text(encoding="utf-8")
    lines = txt.splitlines()
    here = Path(__file__).resolve().parent
    if sys.argv[2] == "-":  # the article alone: Table 1, Table 2 and the numbers of the text
        doc = {"table1": table1(lines), "table2": table2(lines, here / "published_table2.json"), "text": text_numbers(txt)}
        out.mkdir(parents=True, exist_ok=True)
        (out / "article_values.json").write_text(json.dumps(doc, indent=1) + "\n")
        print(f"article: Table 1 {len(doc['table1'])} rows, Table 2 {len(doc['table2'])} rows, {len(doc['text'])} numbers of the text", file=sys.stderr)
        if "--check" in sys.argv:
            committed = json.load(open(Path(sys.argv[sys.argv.index("--check") + 1]) / "published_values.json"))
            bad = [k for k in doc if committed[k] != doc[k]]
            if bad:
                sys.exit("differs from the committed published_values.json: " + ", ".join(bad))
        return
    wb = Path(sys.argv[2])
    gene_sets = {k: [g.upper() for g in ORF_RE.findall(html_text(wb / "Methods" / "Genes" / f"{f}.htm"))] for k, f in PHASE_FILE.items()}
    mth1 = html_text(wb / "Results" / "manual.htm")
    values = {
        "source": {"article": "PMC507881.1.txt (PMC open-access copy)",
                   "website": "http://rulai.cshl.org/kato/S00/ as captured by the Wayback Machine, 2004-08-14 to 2005-01-18"},
        "table1": table1(lines),
        "web_table_a": web_table_a(wb / "Results" / "WebTableA.htm"),
        "table2": table2(lines, here / "published_table2.json"),
        "spreadsheet": spreadsheet(wb / "Methods" / "Arranges" / "forArrange00.xls"),
        "targets": [{"page": f"Results/Target/{k}.htm", "phase": ph, "motifs": ms,
                     "genes": sorted({g.upper() for g in ORF_RE.findall(html_text(wb / "Results" / "Target" / f"{k}.htm"))})}
                    for k, (ph, ms) in TARGET_PAGES.items()],
        "text": text_numbers(txt),
        "website_text": {
            "mth1_cagcag_p": re.search(r"CAGCAG \(p-value\s+in finding single motifs: (2\*10-10)\)", mth1).group(1),
            "mth1_cgcgtc_p": re.search(r"CGCGTC \(p-value in finding single motifs: (2\*10-13)\)", mth1).group(1),
            "mth1_g1_combination_p": re.search(r"p-value in finding motif combinations: (2\*10-11)\)", mth1).group(1),
        },
    }
    docs = {"gene_sets.json": gene_sets, "published_values.json": values}
    out.mkdir(parents=True, exist_ok=True)
    bad = []
    for name, doc in docs.items():
        (out / name).write_text(json.dumps(doc, indent=1) + "\n")
        if "--check" in sys.argv:
            committed = json.load(open(Path(sys.argv[sys.argv.index("--check") + 1]) / name))
            if committed != doc:
                bad.append(name)
    print(f"gene sets {dict((k, len(v)) for k, v in gene_sets.items())}; Table 1 {len(values['table1'])} rows, "
          f"Web Table A {len(values['web_table_a'])} rows, Table 2 {len(values['table2'])} rows, "
          f"spreadsheet {len(values['spreadsheet'])} rows, {len(values['targets'])} target lists", file=sys.stderr)
    if bad:
        sys.exit("differs from the committed copy: " + ", ".join(bad))


if __name__ == "__main__":
    main()
