#!/usr/bin/env bash
# PSI-BLAST under other settings for the subset of psiblast_sensitivity.py (one machine, about
# 4 CPU hours for 42 queries; the full set would be about 60 CPU hours per setting).
#   iter2, iter3, iter5  one run of 5 iterations (-save_each_pssm): the profile after 2, 3 and 5
#                        rounds (iter3 is our setting and must equal the committed profiles)
#   e0.01                3 iterations, inclusion E-value 0.01 instead of the default 0.002
# A query that converges early keeps its last profile for the later rounds.
# Usage: psiblast_sensitivity.sh SUBSET_FA DB OUTDIR JOBS   (PSIBLAST= path to psiblast)
set -euo pipefail
fa=$1; db=$2; out=$3; jobs=$4
psiblast=${PSIBLAST:-psiblast}
mkdir -p "$out"/{queries,raw,iter2,iter3,iter5,e0.01}
awk -v d="$out/queries" '/^>/{name=substr($1,2)} {print > (d "/" name ".fa")}' "$fa"
one() {
  q=$1; name=$(basename "$q" .fa)
  if [ ! -s "$out/iter5/$name.pssm" ]; then
    "$psiblast" -query "$q" -db "$db" -num_iterations 5 -num_threads 1 -out_ascii_pssm "$out/raw/$name.pssm" \
      -save_each_pssm -save_pssm_after_last_round -out /dev/null 2> "$out/raw/$name.err"
    last=""
    for i in 1 2 3 4 5; do
      [ -s "$out/raw/$name.pssm.$i" ] && last="$out/raw/$name.pssm.$i"
      [ "$i" = 2 ] && cp "$last" "$out/iter2/$name.pssm"
      [ "$i" = 3 ] && cp "$last" "$out/iter3/$name.pssm"
    done
    cp "$last" "$out/iter5/$name.pssm"
  fi
  if [ ! -s "$out/e0.01/$name.pssm" ]; then
    "$psiblast" -query "$q" -db "$db" -num_iterations 3 -inclusion_ethresh 0.01 -num_threads 1 \
      -out_ascii_pssm "$out/raw/$name.e.pssm" -save_pssm_after_last_round -out /dev/null 2> "$out/raw/$name.e.err"
    mv "$out/raw/$name.e.pssm" "$out/e0.01/$name.pssm"
  fi
}
export -f one; export out db psiblast
ls "$out"/queries/*.fa | xargs -P "$jobs" -I{} bash -c 'one {}'
