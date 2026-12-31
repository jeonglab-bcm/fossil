"""INDI's 49 features for every one of the 325,221 drug pairs, for each interaction type.

usage: features.py DATA OUT
Writes OUT/features_CRD.npy and OUT/features_NCRD.npy (rows in np.triu_indices order). A known pair's own
interaction is left out of its maximum, as the paper says ("self-similarities ... are excluded").
"""
import os
import sys

import numpy as np
from indi_ddi import pair_features

from common import all_pairs, load

data, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
sims, known = load(data)
pairs = all_pairs(sims[0].shape[0])
for kind, k in known.items():
    np.save(os.path.join(out, f"features_{kind}.npy"), pair_features(sims, k, pairs))
    print(kind, "features done", flush=True)
