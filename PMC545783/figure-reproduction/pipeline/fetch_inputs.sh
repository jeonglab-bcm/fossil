#!/usr/bin/env bash
# Download the paper's inputs and check their SHA-256.
#
#   fetch_inputs.sh OUTDIR [SOURCES]
#
# With SOURCES, files already there are copied instead of downloaded (the local
# PMC545783/sources folder). Downloads:
#   * the paper's PDF (its figures are vector drawings, read by read_published.py) and Additional
#     data files 1 and 2 (the expression values), from PMC's open-access copy on AWS, with
#     Europe PMC as the fallback for the PDF;
#   * the yeast galactose data of Ideker et al. 2001 (5,934 genes, 20 experiments), from a pinned
#     commit of the svn2github mirror of Cytoscape's test data.
set -euo pipefail

OUT=${1:?usage: fetch_inputs.sh OUTDIR [SOURCES]}
SRC=${2:-}
mkdir -p "$OUT/oa" "$OUT/gal"

OA="https://pmc-oa-opendata.s3.amazonaws.com/PMC545783.1"
CYTO="https://raw.githubusercontent.com/svn2github/cytoscape/a3df8f63dba4ec49942027c91ecac6efa920c195/cytoscape/tags/Cyto-2.6.3/testData"

get() {  # get DEST SOURCE_RELATIVE URL [FALLBACK_URL]
  local dest=$1 rel=$2 url=$3 alt=${4:-}
  if [ -n "$SRC" ] && [ -f "$SRC/$rel" ]; then
    cp "$SRC/$rel" "$dest"
  elif ! curl -fsSL --retry 3 --retry-delay 5 -o "$dest" "$url"; then
    [ -n "$alt" ] && curl -fsSL --retry 3 --retry-delay 5 -o "$dest" "$alt"
  fi
}

get "$OUT/oa/PMC545783.1.pdf" oa/PMC545783.1.pdf "$OA/PMC545783.1.pdf" \
  "https://europepmc.org/articles/PMC545783?pdf=render"
get "$OUT/oa/gb-2004-5-11-r92-s1.txt" oa/gb-2004-5-11-r92-s1.txt "$OA/gb-2004-5-11-r92-s1.txt"
get "$OUT/oa/gb-2004-5-11-r92-s2.txt" oa/gb-2004-5-11-r92-s2.txt "$OA/gb-2004-5-11-r92-s2.txt"
get "$OUT/gal/gal.5936x20.mrna" gal/gal.5936x20.mrna "$CYTO/gal.5936x20.mrna"

( cd "$OUT" && sha256sum -c - <<'SUMS'
72ba6b393f1c00a0236b68190096a7aebf22b6e2cde58c25de32a2da42a51aa9  oa/PMC545783.1.pdf
d4ce7f64c1884e9f13af24b0929fca1d0ecbf602e5c4c3b161e08e9ac021e540  oa/gb-2004-5-11-r92-s1.txt
2f59117d0b0df95255d6aa2dc753cdf692d6c67a7c08c9a87d1bae3baf585d2c  oa/gb-2004-5-11-r92-s2.txt
753beaf35aa9365858247385c5959d47b394f805021e4f7521461d5661f210fc  gal/gal.5936x20.mrna
SUMS
)
