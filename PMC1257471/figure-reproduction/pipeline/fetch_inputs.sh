#!/usr/bin/env bash
# Download every input of the PMC1257471 reproduction and check its SHA-256.
#   fetch_inputs.sh DIR [--sources LOCAL_DIR]
# With --sources, files already in LOCAL_DIR (same names) are copied instead of downloaded.
#
# article.pdf      the paper (CC BY 2.0), from PMC's open-access copy: the published values of its vector figures
#                  are read from it. Not committed.
# I2000.html, names.html, tissues.html   the colon data of Alon et al. 1999, from the page the paper cites.
# hedenfalk.rda.gz the breast cancer data of Hedenfalk et al. 2001 as released (3,226 clones, ln ratios), from the
#                  Strimmer lab's data page; the paper's own source (NHGRI) no longer answers.
# leukemia.rda, colon.rda   the first author's own prepared copies of the Golub and Alon data, kept on a page of
#                  J. Jin (Carnegie Mellon). leukemia.rda is the input of Additional data file 3; colon.rda is only
#                  compared with our preparation of the colon data.
set -euo pipefail
out=${1:?usage: fetch_inputs.sh DIR [--sources LOCAL_DIR]}
src=""
if [ "${2:-}" = "--sources" ]; then src=${3:?}; fi
mkdir -p "$out"
PMC=https://pmc-oa-opendata.s3.amazonaws.com/PMC1257471.1
ALON=http://genomics-pubs.princeton.edu/oncology/affydata
CMU=https://www.stat.cmu.edu/~jiashun/Research/software/GenomicsData
# name  sha256  url  [fallback url]
while read -r name sha url alt; do
  [ -z "$name" ] && continue
  if [ -n "$src" ] && [ -f "$src/$name" ]; then
    cp "$src/$name" "$out/$name"
  else
    curl -fsSL --retry 3 -o "$out/$name" "$url" || { [ -n "${alt:-}" ] && curl -fsSL --retry 3 -o "$out/$name" "$alt"; }
  fi
  echo "$sha  $out/$name" | sha256sum -c --quiet -
done <<LIST
article.pdf 41607f2874850d9a80fcc593d3965325f0bcf18af99861bd9b611959da55849e $PMC/PMC1257471.1.pdf
I2000.html 74cc7b47d40a0fbca8dde05f42bcb799b7babad29ea634139a221bb4386b1c3d $ALON/I2000.html
names.html 42fadac4d80d665157147f54c68ce4779e4eff360f931209b79aa6e3f0b17a45 $ALON/names.html
tissues.html 0c5b377c5dd5544d015bff479a4260d5ccf0bcf98657f600a1d37e34193e0f52 $ALON/tissues.html
hedenfalk.rda.gz ee75570b7743185672fb2675e642968a4e5529da1d589c8f0960a06d5fe631c6 https://strimmerlab.github.io/data/hedenfalk.rda.gz https://raw.githubusercontent.com/strimmerlab/strimmerlab.github.io/master/data/hedenfalk.rda.gz
leukemia.rda 7a34491e3993da7e7313ae4dc346ec624444f98ab1bce402f42c5da3f3606dd2 $CMU/ALL/leukemia.rda
colon.rda b86e851a4812467c4ad2b91d1dc3efb6500e56004ecfe998d9282de9be95fc96 $CMU/Colon/colon.rda
LIST
echo "inputs ok"
