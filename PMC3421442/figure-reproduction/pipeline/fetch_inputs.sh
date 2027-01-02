#!/usr/bin/env bash
# Download the paper's supplement from PMC's open-access copy on AWS, check each SHA-256 and unpack the matrices.
#
#   fetch_inputs.sh DIR [--paper] [--sources LOCAL_DIR]
#
# Always: msb201226-s4.zip (Supplementary File S1: seven drug-drug similarity matrices and the CRD and NCRD
# interaction matrices of 807 drugs, blinded IDs), msb201226-s2.txt (Table S2, the novel predictions) and
# msb201226-s3.xls (Table S3). The paper and its supplement are CC BY-NC-SA 3.0; nothing of them is committed
# except the three pictures under published/.
# --paper: also msb201226-s1.pdf (Supplementary Information), whose embedded pictures of Figs S1, S6 and S7
#   main.nf --extract compares with published/.
# There is no fallback mirror: Europe PMC's web service answered 500 and its archive 403 on 2026-12-30.
# --sources reuses local copies (same file names) instead of downloading.
set -euo pipefail
out="$1"; shift
src=""; paper=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --sources) src="$2"; shift 2 ;;
    --paper) paper=1; shift ;;
    *) echo "unknown argument $1" >&2; exit 2 ;;
  esac
done
mkdir -p "$out"
BASE=https://pmc-oa-opendata.s3.amazonaws.com/PMC3421442.1
declare -A SHA=(
  [msb201226-s4.zip]=d1ecd37ed1ecc2269fb18803a6b143527215b7a5409f47e81877c85a24d528b1
  [msb201226-s2.txt]=af7edaf3aba58848be72a60f484c2a21eff94ce1d06e515b6501cd818317f7d0
  [msb201226-s3.xls]=bf666bc59122611315bdf4cab0a02de51bf1823adb2b380a40cce105435ed9b4
)
if [[ $paper == 1 ]]; then
  SHA[msb201226-s1.pdf]=b1311409487b117ddccd734d65a012fcbc8da98ea94d08bff145704d1ee8b95f
fi
for f in "${!SHA[@]}"; do
  if [[ -n "$src" && -f "$src/$f" ]]; then
    cp "$src/$f" "$out/$f"
  else
    curl -fsSL --retry 3 -o "$out/$f" "$BASE/$f" || { echo "download failed: $f" >&2; exit 1; }
  fi
  got=$(sha256sum "$out/$f" | cut -d' ' -f1)
  if [[ "$got" != "${SHA[$f]}" ]]; then echo "SHA-256 mismatch for $f: $got" >&2; exit 1; fi
done
# Nine plain-text matrices, 807 x 807 each; take exactly these names and nothing else from the archive.
python3 -I - "$out/msb201226-s4.zip" "$out" <<'PY'
import sys, zipfile
names = ["chemicalSimilarityMat", "ligandSimilarityMat", "SideEffectSimilarityMat", "ATCSimilarityMat", "seqSimilarityMat",
         "distSimilarityMat", "GOSimilarityMat", "CRDInteractionMat", "NCRDInteractionMat"]
z = zipfile.ZipFile(sys.argv[1])
for n in names:
    open(f"{sys.argv[2]}/{n}", "wb").write(z.read(n))
PY
rm "$out/msb201226-s4.zip"
echo "fetched ${#SHA[@]} files into $out" >&2
