#!/usr/bin/env python3
"""Sensitivity of the predictions to the PSI-BLAST settings, on a subset of chains.

The paper names PSI-BLAST on nr but gives no settings; our profiles use 3 iterations and the
BLAST+ defaults (inclusion E-value 0.002) on UniRef100 2010_01. Rerunning PSI-BLAST for all 2,850
sequences costs about 60 CPU hours per setting, so this test reruns it for a random subset of the
CV chains (seeded) and the two proteins of Figs 8 and 9, under each setting, and predicts them with
the models trained on the committed profiles: each CV chain with the fold model that did not see
it, Figs 8 and 9 with the model trained on all CV chains (as scan_proteome.py does). The swap
changes only the profiles of the test chains. A hypothesis test, never agreement.

Usage:
  psiblast_sensitivity.py select SVM_DIR CHAINS_TSV SAMPLE_FA N_ZINC N_FREE SEED OUT_FA
  psiblast_sensitivity.py evaluate SVM_DIR HUMAN_NPZ OUT_JSON NAME=PSSM_DIR [NAME=PSSM_DIR ...]
NAME=PSSM_DIR gives one setting: a directory of ASCII PSSMs (run_psiblast.sh), one per query.
The committed profiles are always scored too, as "committed".
"""
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import spsvm

import evaluate
import scan_proteome

FIGS = (scan_proteome.FIG8, scan_proteome.FIG9)


def cv_candidates(svm_dir):
    cands, folds = defaultdict(dict), {}
    for r in csv.DictReader(open(Path(svm_dir) / "candidates.tsv"), delimiter="\t"):
        if r["variant"] == "CH" and r["set"] == "cv":
            cands[r["chain"]][int(r["pos"])] = int(r["label"])
            folds[r["chain"]] = r["fold"]
    return cands, folds


def select(svm_dir, chains_tsv, sample_fa, n_zinc, n_free, seed, out_fa):
    cands, _ = cv_candidates(svm_dir)
    zinc = sorted(c for c in cands if any(cands[c].values()))
    free = sorted(c for c in cands if not any(cands[c].values()))
    rng = random.Random(int(seed))
    chosen = sorted(rng.sample(zinc, int(n_zinc))) + sorted(rng.sample(free, int(n_free)))
    seqs = {r["chain"]: r["sequence"] for r in csv.DictReader(open(chains_tsv), delimiter="\t")}
    human, name = {}, None
    for line in open(sample_fa):
        line = line.strip()
        if line.startswith(">"):
            name = line[1:].split()[0]
            human[name] = ""
        elif name:
            human[name] += line
    with open(out_fa, "w") as f:
        for c in chosen:
            f.write(f">{c}\n{seqs[c]}\n")
        for spec in FIGS:
            f.write(f">{spec['protein']}\n{human[spec['protein']]}\n")
    print(f"{len(chosen)} CV chains ({n_zinc} with zinc, {n_free} without) and {len(FIGS)} human proteins")


def residue_rows(model, chain):
    loc, sp = model.margins(chain)
    probs = spsvm.gate(loc, sp, model.params)
    return [{"chain": chain.name, "pos": p, "aa": chain.sequence[p], "label": chain.candidates[p],
             "p_local": probs[p]["local"], "p_gated": probs[p]["gated"]} for p in sorted(chain.candidates)]


def evaluate_settings(svm_dir, human_npz, out_json, *settings):
    profiles = spsvm.read_profiles(Path(svm_dir) / "profiles.npz")
    human = spsvm.read_profiles(human_npz)
    cands, folds = cv_candidates(svm_dir)
    sets = {}
    for s in settings:
        name, d = s.split("=", 1)
        sets[name] = {p.stem: spsvm.read_ascii_pssm(p) for p in sorted(Path(d).glob("*.pssm"))}
    names = sorted(set.intersection(*(set(v) for v in sets.values())))
    subset = [n for n in names if n in cands]
    for n in subset:  # the swapped profile must be of the same sequence
        for v in sets.values():
            assert v[n].sequence == profiles[n].sequence, n
    chains = {c: spsvm.Chain(c, profiles[c].sequence, spsvm.descriptors(profiles[c]), cands[c]) for c in sorted(cands)}
    models = {k: spsvm.SPSVM("CH").fit([c for n, c in chains.items() if folds[n] != k]) for k in sorted(set(folds[n] for n in subset))}
    full = spsvm.SPSVM("CH").fit(list(chains.values()))

    def score(prof_of):
        rows = []
        for n in subset:
            p = prof_of(n)
            rows += residue_rows(models[folds[n]], spsvm.Chain(n, p.sequence, spsvm.descriptors(p), cands[n]))
        m = {}
        for label, key in (("local", "p_local"), ("gated", "p_gated")):
            x = evaluate.residue_metrics(rows, key)
            m[f"{label} AURPC"], m[f"{label} AUC"] = round(x["aurpc_ap"], 4), round(x["auc"], 4)
        figs = {}
        for spec in FIGS:
            prot = spec["protein"]
            if prot not in names:
                continue
            p = prof_of(prot)
            ch = spsvm.chain_from_profile(prot, p, residues="CH", min_weight=scan_proteome.MIN_WEIGHT)
            pr = spsvm.gate(*full.margins(ch), full.params)
            figs[prot] = {k: (round(pr[q - 1]["gated"], 2) if (q - 1) in pr else None) for k, q in spec["residues"].items()}
            figs[prot]["called"] = bool(spsvm.predict_protein(pr, 0.7, 3))
        return m, figs, {(r["chain"], r["pos"]): r["p_gated"] for r in rows}

    res = {"chains": len(subset), "with_zinc": sum(1 for n in subset if any(cands[n].values())),
           "candidates": sum(len(cands[n]) for n in subset),
           "binding": sum(sum(cands[n].values()) for n in subset), "settings": {}}
    base_m, base_f, base_p = score(lambda n: profiles[n] if n in profiles else human[n])
    res["settings"]["committed"] = {"metrics": base_m, "figs": base_f}
    for name, v in sets.items():
        m, f, p = score(lambda n, v=v: v[n])
        d = np.array([abs(p[k] - base_p[k]) for k in base_p])
        prof_diff = [float(np.abs(spsvm.descriptors(v[n]) - spsvm.descriptors(profiles[n] if n in profiles else human[n])).max()) for n in names]
        res["settings"][name] = {"metrics": m, "figs": f,
                                 "gated_probability_change": {"median": round(float(np.median(d)), 4), "max": round(float(d.max()), 4)},
                                 "profiles_identical_to_committed": sum(1 for x in prof_diff if x == 0), "profiles": len(names)}
    json.dump(res, open(out_json, "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    {"select": select, "evaluate": evaluate_settings}[cmd](*a)
