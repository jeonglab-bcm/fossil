"""Write the package's example data: a small synthetic drug set, and the expected features.

    python3 scripts/make_example_data.py            # writes into src/indi_ddi/data/

40 synthetic drugs in four groups of 10. Two similarity measures, "structure" and "target", are high inside a
group and low between groups, with noise. Interactions are common between groups 0 and 1 and between groups
2 and 3, and rare elsewhere. Nothing here comes from the paper's data.

The expected output does not come from the package. This script computes INDI's score straight from the
formula of the paper, with plain loops and no code shared with indi_ddi:

    F[S1, S2](d1, d2) = max over known (i, j), other than (d1, d2) itself, of sqrt(S1(d1, i) * S2(d2, j))

where each known interaction is taken in both orders. Compare at an absolute tolerance of 1e-9 (the files
hold 9 decimals).
"""
import csv
import math
import random
from pathlib import Path

N, GROUP = 40, 10
out = Path(__file__).resolve().parent.parent / "src" / "indi_ddi" / "data"
rnd = random.Random(592)  # the paper's article number


def similarity(noise_groups):
    """Symmetric, 1 on the diagonal, 3 decimals: high within a group, low between groups."""
    group = [i // GROUP for i in range(N)]
    for i in noise_groups:  # a few drugs sit in another group under this measure
        group[i] = (group[i] + 1) % 4
    m = [[0.0] * N for _ in range(N)]
    for i in range(N):
        m[i][i] = 1.0
        for j in range(i + 1, N):
            v = rnd.uniform(0.55, 0.95) if group[i] == group[j] else rnd.uniform(0.02, 0.35)
            m[i][j] = m[j][i] = round(v, 3)
    return m


structure = similarity([3, 17, 26])
target = similarity([8, 12, 31, 39])
known = [[0] * N for _ in range(N)]
for i in range(N):
    for j in range(i + 1, N):
        gi, gj = i // GROUP, j // GROUP
        p = 0.7 if (gi, gj) in ((0, 1), (2, 3)) else 0.03
        if rnd.random() < p:
            known[i][j] = known[j][i] = 1

pairs = []
linked = [(i, j) for i in range(N) for j in range(i + 1, N) if known[i][j]]
free = [(i, j) for i in range(N) for j in range(i + 1, N) if not known[i][j]]
pairs = sorted(rnd.sample(linked, 10) + rnd.sample(free, 10))


def score(s1, s2, d1, d2):
    best = 0.0
    for i in range(N):
        for j in range(N):
            if known[i][j] and {i, j} != {d1, d2}:
                best = max(best, s1[d1][i] * s2[d2][j])
    return math.sqrt(best)


def write_matrix(name, m, fmt):
    with open(out / name, "w") as f:
        for row in m:
            f.write("\t".join(fmt.format(v) for v in row) + "\n")


write_matrix("similarity_structure.tsv", structure, "{:.3f}")
write_matrix("similarity_target.tsv", target, "{:.3f}")
write_matrix("interactions.tsv", known, "{:d}")
with open(out / "query_pairs.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["drug1", "drug2"])
    w.writerows(pairs)
with open(out / "expected_features.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["drug1", "drug2", "structure|structure", "structure|target", "target|structure", "target|target"])
    for d1, d2 in pairs:
        w.writerow([d1, d2] + [f"{score(a, b, d1, d2):.9f}" for a in (structure, target) for b in (structure, target)])
print("known interactions:", len(linked), "query pairs:", len(pairs))
