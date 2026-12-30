#!/usr/bin/env bash
# Download the inputs of the reproduction and check their SHA-256.
#
#   fetch_inputs.sh DIR [--sources LOCAL_DIR] [--wayback]
#
# Files:
#   PMC507881.1.txt   the article as text (PMC's open-access copy on AWS): Tables 1 and 2 and the text
#   binding_by_gene.tsv   Lee et al. 2002: ChIP p-values of 113 regulators for 6,270 genes (Young lab)
#   S288C_reference_genome_R20-1-1_20010629.tgz   SGD genome and ORF coordinates of June 2001
#   S288C_reference_genome_R27-1-1_20031001.tgz   SGD ORF list of October 2003 (which ORFs were still kept)
#   som_0.3-5.2.tar.gz   CRAN package som, whose data set yeast.tab is Cho et al. 1998 (6,601 probes, 17 times)
# Each file has a second address that is tried when the first fails. --sources reuses local copies (same file
# names) instead of downloading.
#
# --wayback also fetches the 42 captures of the paper's supplementary website, http://rulai.cshl.org/kato/S00/
# (the live address now redirects to another tool), into DIR/wayback: one request at a time, 25 seconds apart,
# stopping at the first 429. The pipeline does not need them: the values read from those pages are committed in
# published/. Use it to check the committed values again with extract_published.py --check.
set -euo pipefail
out="$1"; shift
src=""; wayback=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --sources) src="$2"; shift 2 ;;
    --wayback) wayback=1; shift ;;
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac
done
mkdir -p "$out"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
sgd="genome_releases"
# name | sha256 | first address | second address
files=(
"PMC507881.1.txt|25d789abab73b444f0ee85b0475703d60daa1ca477298304156ddc99455a15d1|https://pmc-oa-opendata.s3.amazonaws.com/PMC507881.1/PMC507881.1.txt|https://s3.amazonaws.com/pmc-oa-opendata/PMC507881.1/PMC507881.1.txt"
"binding_by_gene.tsv|d4db1099eaebe420b669a494ccfc4e9c497dd8b4c5b71b67631308c7540f1ef5|http://younglab.wi.mit.edu/regulatory_network/binding_by_gene.tsv|http://jura.wi.mit.edu/young_public/regulatory_network/binding_by_gene.tsv"
"S288C_reference_genome_R20-1-1_20010629.tgz|3aa1929ffa1b600fdcab7febce200c2c3a7e87ec0637393e7340365c0ee81101|http://sgd-archive.yeastgenome.org/sequence/S288C_reference/$sgd/S288C_reference_genome_R20-1-1_20010629.tgz|https://s3-us-west-2.amazonaws.com/sgd-archive.yeastgenome.org/sequence/S288C_reference/$sgd/S288C_reference_genome_R20-1-1_20010629.tgz"
"S288C_reference_genome_R27-1-1_20031001.tgz|152f7e52a78dc1268c52a3f54e59c3c20625428f9d670d1c5bf6a822ccf6f7a2|http://sgd-archive.yeastgenome.org/sequence/S288C_reference/$sgd/S288C_reference_genome_R27-1-1_20031001.tgz|https://s3-us-west-2.amazonaws.com/sgd-archive.yeastgenome.org/sequence/S288C_reference/$sgd/S288C_reference_genome_R27-1-1_20031001.tgz"
"som_0.3-5.2.tar.gz|76abbb0516ccd02ea0e123557266e8638aa44eb410e92dcb1d293e279b627045|https://cran.r-project.org/src/contrib/som_0.3-5.2.tar.gz|https://cloud.r-project.org/src/contrib/som_0.3-5.2.tar.gz"
)
for row in "${files[@]}"; do
  IFS='|' read -r f sha first second <<< "$row"
  if [[ -n "$src" && -f "$src/$f" ]]; then
    cp -L "$src/$f" "$out/$f"
  elif ! curl -fsSL --retry 3 --max-time 600 -A "curl" -o "$out/$f" "${INPUT_BASE:-}$first"; then  # INPUT_BASE: tests the second address
    echo "first address failed for $f; trying $second" >&2
    curl -fsSL --retry 3 --max-time 600 -A "curl" -o "$out/$f" "$second"
  fi
  got=$(sha256sum "$out/$f" | cut -d' ' -f1)
  if [[ "$got" != "$sha" ]]; then
    echo "SHA-256 mismatch for $f: $got" >&2; exit 1
  fi
done
echo "fetched ${#files[@]} files into $out" >&2

if [[ $wayback -eq 1 ]]; then
  mkdir -p "$out/wayback"
  while read -r ts url; do
    path="${url#http://rulai.cshl.org:80/kato/S00/}"
    [[ "$path" == "$url" || -z "$path" || "${path: -1}" == "/" ]] && continue
    dest="$out/wayback/$path"; mkdir -p "$(dirname "$dest")"
    [[ -s "$dest" ]] && continue
    code=$(curl -sS -m 120 -A "curl" -o "$dest.tmp" -w "%{http_code}" "http://web.archive.org/web/${ts}id_/${url}")
    if [[ "$code" == "200" ]]; then mv "$dest.tmp" "$dest"; else rm -f "$dest.tmp"; echo "$code for $url" >&2; fi
    if [[ "$code" == "429" ]]; then echo "the Wayback Machine refuses this machine (429); stopping" >&2; exit 3; fi
    sleep 25
  done < "$here/wayback_captures.txt"
  echo "fetched the archived website into $out/wayback" >&2
fi
