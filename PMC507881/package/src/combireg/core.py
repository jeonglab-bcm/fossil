"""The method of Kato et al. 2004: over-represented motifs, motif combinations, expression coherence and
over-represented transcription factors.

Implemented from the paper's Materials and methods and from the methods pages of its supplementary website
(http://rulai.cshl.org/kato/S00/, read from the Wayback Machine's 2004 captures). The authors' program was
never released.

Steps, in the paper's order:

1. `single_motifs`: all 6- to 9-mers of a foreground set of promoters are tested against a background set with
   the Yates-corrected 2 x 2 contingency test on word occurrences (both strands), filtered and merged.
2. `combinations`: single motifs, pairs and triples are tested on the number of promoters that hold every
   motif of the combination, then merged.
3. `asd_score`: the average standard deviation score of the expression profiles of a set of genes.
4. `overrepresented_tfs`: the transcription factors bound to more of a set of promoters than chance gives
   (hypergeometric upper tail).
"""

from __future__ import annotations

import math
from itertools import combinations as _itercomb

import numpy as np

LENGTHS = (6, 7, 8, 9)
_COMP = str.maketrans("ACGT", "TGCA")
_CODE = np.full(256, -1, dtype=np.int64)
for _i, _c in enumerate("ACGT"):
    _CODE[ord(_c)] = _i
    _CODE[ord(_c.lower())] = _i


# ---------------------------------------------------------------------------------------------- words

def revcomp(word: str) -> str:
    """Reverse complement of a DNA word."""
    return word.upper().translate(_COMP)[::-1]


def canonical(word: str) -> str:
    """The word or its reverse complement, whichever sorts first. A motif is counted on both strands, so the
    two are one motif. The supplementary website writes motifs this way (TTAGGAA for TTCCTAA)."""
    word = word.upper()
    return min(word, revcomp(word))


def is_simple_repeat(word: str, max_unit: int = 3) -> bool:
    """True for a repeat of a unit of one to `max_unit` letters that runs beyond two full units: AAAAAA,
    ATATATA and CAACAAC are simple repeats, CAGCAG (two units and no more) is not.

    The paper excludes "simple repeat motifs like AAAAAA, ATATATA and so on" without a definition. This one
    was chosen because the website's Web Table A keeps CAGCAG and has no CAACAAC."""
    word = word.upper()
    n = len(word)
    return any(n > 2 * p and all(word[i] == word[i % p] for i in range(n)) for p in range(1, max_unit + 1))


def _word_of(code: int, k: int) -> str:
    return "".join("ACGT"[(code >> (2 * (k - 1 - i))) & 3] for i in range(k))


def _code_of(word: str) -> int:
    code = 0
    for ch in word:
        code = code * 4 + "ACGT".index(ch)
    return code


def _canonical_codes(seq: str, k: int) -> np.ndarray:
    """Canonical code of the k-mer at each position of seq; positions with a letter other than ACGT are dropped."""
    a = _CODE[np.frombuffer(seq.encode("ascii", "replace"), dtype=np.uint8)]
    n = len(a) - k + 1
    if n <= 0:
        return np.empty(0, dtype=np.int64)
    bad = np.zeros(n, dtype=bool)
    fwd = np.zeros(n, dtype=np.int64)
    rev = np.zeros(n, dtype=np.int64)
    for i in range(k):
        x = a[i:i + n]
        bad |= x < 0
        fwd = fwd * 4 + np.where(x < 0, 0, x)
        rev = rev + (3 - np.where(x < 0, 0, x)) * (4 ** i)
    return np.minimum(fwd, rev)[~bad]


class Promoters:
    """Upstream sequences indexed for word counting.

    `sequences` maps a gene name to its upstream sequence. An occurrence of a word is a position where the
    word or its reverse complement starts, so both strands are counted and a palindrome is counted once.
    """

    def __init__(self, sequences: dict[str, str], lengths=LENGTHS):
        if not sequences:
            raise ValueError("no sequences given")
        self.genes = list(sequences)
        self.index = {g: i for i, g in enumerate(self.genes)}
        self.sequences = {g: s.upper() for g, s in sequences.items()}
        self.lengths = tuple(lengths)
        self._gene = {}
        self._code = {}
        for k in self.lengths:
            gi, co = [], []
            for i, g in enumerate(self.genes):
                c = _canonical_codes(self.sequences[g], k)
                co.append(c)
                gi.append(np.full(len(c), i, dtype=np.int64))
            self._gene[k] = np.concatenate(gi)
            self._code[k] = np.concatenate(co)

    def mask(self, genes) -> np.ndarray:
        """Boolean vector over the promoters, true for the genes given (names not in the set are ignored)."""
        m = np.zeros(len(self.genes), dtype=bool)
        for g in genes:
            i = self.index.get(g)
            if i is not None:
                m[i] = True
        return m

    def occurrences(self, genes, k: int) -> np.ndarray:
        """Occurrences of every canonical k-mer in the promoters of `genes`, indexed by word code."""
        m = self.mask(genes) if not isinstance(genes, np.ndarray) else genes
        return np.bincount(self._code[k][m[self._gene[k]]], minlength=4 ** k)

    def has(self, word: str) -> np.ndarray:
        """Boolean vector over the promoters: the word occurs on either strand."""
        word = canonical(word)
        k = len(word)
        if k in self.lengths:
            hit = self._gene[k][self._code[k] == _code_of(word)]
        else:
            rc = revcomp(word)
            hit = [i for i, g in enumerate(self.genes) if word in self.sequences[g] or rc in self.sequences[g]]
        m = np.zeros(len(self.genes), dtype=bool)
        m[np.asarray(hit, dtype=np.int64)] = True
        return m


# ------------------------------------------------------------------------------------------- statistics

def yates_chi2(a, b, c, d):
    """Equation 1 of the paper: N (|ad - bc| - N/2)^2 / ((a+b)(c+d)(a+c)(b+d)), N = a+b+c+d.
    Works on numbers or arrays; 0 where a margin is empty."""
    a, b, c, d = (np.asarray(x, dtype=np.float64) for x in (a, b, c, d))
    n = a + b + c + d
    den = (a + b) * (c + d) * (a + c) * (b + d)
    num = n * (np.abs(a * d - b * c) - n / 2.0) ** 2
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.where(den > 0, num / den, 0.0)
    return out if out.ndim else float(out)


def chi2_pvalue(x: float) -> float:
    """Upper tail of the chi-square distribution with one degree of freedom."""
    return math.erfc(math.sqrt(max(x, 0.0) / 2.0))


def chi2_log10p(x: float) -> float:
    """log10 of `chi2_pvalue`, also where the p-value itself underflows."""
    p = chi2_pvalue(x)
    if p > 1e-290:
        return math.log10(p) if p > 0 else -math.inf
    z = math.sqrt(x / 2.0)  # erfc(z) ~ exp(-z^2) / (z sqrt(pi)) (1 - 1/(2 z^2))
    return (-z * z - math.log(z * math.sqrt(math.pi)) + math.log1p(-1.0 / (2 * z * z))) / math.log(10)


def hypergeom_upper(K: int, T: int, k: int, t: int) -> float:
    """P(X >= t) when k promoters are drawn from K of which T are bound: the paper's p-value of an
    over-represented TF."""
    if not (0 <= T <= K and 0 <= k <= K):
        raise ValueError("need 0 <= T <= K and 0 <= k <= K")
    lo, hi = max(t, 0, k - (K - T)), min(k, T)
    if lo > hi:
        return 0.0
    if lo <= max(0, k - (K - T)):
        return 1.0
    lc = lambda n, r: math.lgamma(n + 1) - math.lgamma(r + 1) - math.lgamma(n - r + 1)
    den = lc(K, k)
    return min(1.0, math.fsum(math.exp(lc(T, i) + lc(K - T, k - i) - den) for i in range(lo, hi + 1)))


# --------------------------------------------------------------------------------------- single motifs

def _overlap_extension(w1: str, w2: str, max_gaps: int = 2):
    """Exact alignments of w1 and w2 whose outer gaps sum to at most `max_gaps`; yields the extended words.
    CGCGAA- and -GCGAAA give CGCGAAA."""
    for off in range(-max_gaps, max_gaps + 1):  # w2 starts `off` letters after w1
        left = abs(off)
        end1, end2 = len(w1), off + len(w2)
        right = abs(end2 - end1)
        if left + right > max_gaps or left + right == 0:
            continue
        lo, hi = max(0, off), min(end1, end2)
        if hi - lo < 1 or w1[lo:hi] != w2[lo - off:hi - off]:
            continue
        start = min(0, off)
        ext = "".join(w1[i] if 0 <= i < end1 else w2[i - off] for i in range(start, max(end1, end2)))
        yield ext


def merge_motifs(motifs: list[dict], max_gaps: int = 2) -> list[dict]:
    """The paper's merging of redundant motifs. Two motifs are similar when they align exactly with outer gaps
    within `max_gaps` (CGCGAA- and -GCGAAA). The pair is extended by filling the gaps (CGCGAAA). If the
    extended motif is in the list and its p-value is below that of each motif of the pair, those motifs are
    artifacts of it and are deleted. Repeated until the list stops changing. Either strand is tried.

    When one motif of a pair contains the other, the extended motif is the longer one, and the shorter one is
    deleted if its p-value is the weaker. The website's text does not say this, but its Web Table A needs it
    (CGCGAAA and CGCGAA are absent from the STB1 rows, where CGCGAAAA is stronger)."""
    cur = {m["motif"]: m for m in motifs}
    while True:
        drop = set()
        names = list(cur)
        for w1, w2 in _itercomb(names, 2):
            for a in (w1, revcomp(w1)):
                for b in (w2, revcomp(w2)):
                    for ext in _overlap_extension(a, b, max_gaps):
                        e = cur.get(canonical(ext))
                        if e is None:
                            continue
                        rest = [w for w in (w1, w2) if w != e["motif"]]
                        if all(e["chi2"] > cur[w]["chi2"] for w in rest):
                            drop.update(rest)
        if not drop:
            return list(cur.values())
        for w in drop:
            del cur[w]


def single_motifs(promoters: Promoters, foreground, background, well_distributed_in=None, *,
                  p_threshold: float = 1e-8, top: int = 10, min_sequences: int = 26, min_occurrences: int = 10,
                  merge: bool = True, lengths=None) -> list[dict]:
    """Step 1: the over-represented words of the foreground promoters against the background promoters.

    For every 6- to 9-mer, a and c are its occurrences in the foreground and the background (both strands) and
    b and d the occurrences of every other word of that length. A motif is kept when its Yates-corrected
    p-value (two-sided) is below `p_threshold`, it is more frequent in the foreground, it occurs in at least
    `min_sequences` promoters of `well_distributed_in` (the paper: more than 25 of all cell-cycle genes;
    skipped when None), a >= `min_occurrences`, and it is not a simple repeat. Of these, the `top` by p-value
    are taken (0 for all) and merged (`merge_motifs`). Returned in order of p-value, each with its counts
    a, b, c, d, `chi2`, `p`, `log10p`, `sequences` and `rank` (before merging).
    """
    fg, bg = promoters.mask(foreground), promoters.mask(background)
    wd = promoters.mask(well_distributed_in) if well_distributed_in is not None else None
    cut = _chi2_cut(p_threshold)
    found = []
    for k in (lengths or promoters.lengths):
        a = promoters.occurrences(fg, k).astype(np.float64)
        c = promoters.occurrences(bg, k).astype(np.float64)
        na, nc = a.sum(), c.sum()
        chi = yates_chi2(a, na - a, c, nc - c)
        over = np.log((a + 1) / (na + 4.0 ** k)) - np.log((c + 1) / (nc + 4.0 ** k)) > 0
        for code in np.nonzero((chi > cut) & over & (a >= 1))[0]:
            w = _word_of(int(code), k)
            found.append({"motif": w, "length": k, "a": int(a[code]), "b": int(na - a[code]), "c": int(c[code]),
                          "d": int(nc - c[code]), "chi2": float(chi[code])})
    found.sort(key=lambda m: (-m["chi2"], m["motif"]))
    kept = []
    for m in found:
        if top and len(kept) >= top:
            break
        if m["a"] < min_occurrences or is_simple_repeat(m["motif"]):
            continue
        if wd is not None:
            m["sequences"] = int((promoters.has(m["motif"]) & wd).sum())
            if m["sequences"] < min_sequences:
                continue
        m["p"] = chi2_pvalue(m["chi2"])
        m["log10p"] = chi2_log10p(m["chi2"])
        kept.append(m)
    for r, m in enumerate(kept, 1):
        m["rank"] = r
    if merge:
        kept = sorted(merge_motifs(kept), key=lambda m: m["rank"])
    return kept


def word_test(promoters: Promoters, word: str, foreground, background) -> dict:
    """Equation 1 for one word: its occurrences a and c in the foreground and background promoters (both
    strands) against the occurrences b and d of every other word of its length."""
    word = canonical(word)
    k = len(word)
    if k not in promoters.lengths:
        raise ValueError(f"words of length {k} are not indexed (lengths {promoters.lengths})")
    fa, ba = promoters.occurrences(promoters.mask(foreground), k), promoters.occurrences(promoters.mask(background), k)
    code = _code_of(word)
    a, c, na, nc = int(fa[code]), int(ba[code]), int(fa.sum()), int(ba.sum())
    chi = float(yates_chi2(a, na - a, c, nc - c))
    over = math.log((a + 1) / (na + 4.0 ** k)) - math.log((c + 1) / (nc + 4.0 ** k)) > 0
    return {"motif": word, "length": k, "a": a, "b": na - a, "c": c, "d": nc - c, "chi2": chi,
            "p": chi2_pvalue(chi), "log10p": chi2_log10p(chi), "over_represented": over}


def _chi2_cut(p: float) -> float:
    """The chi-square value whose upper tail is p (bisection on log10 p)."""
    lo, hi, target = 0.0, 5000.0, math.log10(p)
    for _ in range(200):
        mid = (lo + hi) / 2
        if chi2_log10p(mid) > target:
            lo = mid
        else:
            hi = mid
    return hi


# ---------------------------------------------------------------------------------------- combinations

def presence_matrix(promoters: Promoters, motifs) -> np.ndarray:
    """Promoters x motifs boolean matrix: the motif occurs in the promoter on either strand."""
    return np.column_stack([promoters.has(m) for m in motifs]) if len(motifs) else np.zeros((len(promoters.genes), 0), bool)


def combination_test(with_fg: int, n_fg: int, with_bg: int, n_bg: int) -> dict:
    """Equation 1 on promoters: a and b are the foreground promoters with and without the combination, c and d
    the same in the background."""
    a, b, c, d = with_fg, n_fg - with_fg, with_bg, n_bg - with_bg
    chi = float(yates_chi2(a, b, c, d))
    return {"a": int(a), "b": int(b), "c": int(c), "d": int(d), "chi2": chi, "p": chi2_pvalue(chi),
            "log10p": chi2_log10p(chi)}


def combinations(promoters: Promoters, motifs, foreground, background, *, max_order: int = 3,
                 p_threshold: float = 2e-5, min_promoters: int = 8, merge: bool = True,
                 pair_p_threshold: float = 2e-5) -> list[dict]:
    """Step 2: over-represented combinations of up to `max_order` motifs.

    A promoter has a combination when it holds every motif of it, on either strand and in any order. A
    combination is kept when its p-value is below `p_threshold`, at least `min_promoters` foreground promoters
    have it, and it is more frequent in the foreground. The paper uses 2e-5 and 8, and 2e-15 and 60 for G1.
    The list is then merged (`merge_combinations`).
    """
    motifs = [canonical(m) for m in motifs]
    if len(set(motifs)) != len(motifs):
        raise ValueError("motifs repeat (a motif and its reverse complement are one motif)")
    P = presence_matrix(promoters, motifs)
    F = P[promoters.mask(foreground)].astype(np.int64)
    B = P[promoters.mask(background)].astype(np.int64)
    nf, nb, M = len(F), len(B), len(motifs)
    cut = _chi2_cut(p_threshold)
    out = []

    def consider(idx, a, c):
        if a < min_promoters or a * nb <= c * nf:
            return
        r = combination_test(int(a), nf, int(c), nb)
        if r["chi2"] > cut:
            r["motifs"] = tuple(sorted(motifs[i] for i in idx))
            out.append(r)

    for i in range(M):
        consider((i,), F[:, i].sum(), B[:, i].sum())
    if max_order >= 2:
        FF, BB = F.T @ F, B.T @ B
        for i in range(M):
            for j in range(i + 1, M):
                consider((i, j), FF[i, j], BB[i, j])
                if max_order >= 3 and FF[i, j] >= min_promoters and j + 1 < M:
                    fa = (F[:, i] * F[:, j]) @ F[:, j + 1:]
                    ba = (B[:, i] * B[:, j]) @ B[:, j + 1:]
                    for off in np.nonzero(fa >= min_promoters)[0]:
                        consider((i, j, j + 1 + int(off)), fa[off], ba[off])
    out.sort(key=lambda r: (-r["chi2"], r["motifs"]))
    if merge:
        out = merge_combinations(out, promoters, foreground, pair_p_threshold)
    return out


def merge_combinations(combos: list[dict], promoters: Promoters, foreground, pair_p_threshold: float = 2e-5) -> list[dict]:
    """The paper's merging of redundant combinations. Two combinations are associated when the test of
    independence of their presence over the foreground promoters (Equation 1) gives p < `pair_p_threshold`.
    If the union of their motifs is in the list with a p-value below both, the two are deleted. Repeated until
    the list stops changing."""
    fg = promoters.mask(foreground)
    cache = {}

    def vec(ms):
        if ms not in cache:
            v = np.ones(int(fg.sum()), dtype=bool)
            for m in ms:
                v &= promoters.has(m)[fg]
            cache[ms] = v
        return cache[ms]

    cut = _chi2_cut(pair_p_threshold)
    cur = {c["motifs"]: c for c in combos}
    while True:
        drop = set()
        keys = list(cur)
        for k1, k2 in _itercomb(keys, 2):
            u = tuple(sorted(set(k1) | set(k2)))
            e = cur.get(u)
            if e is None or u in (k1, k2):
                continue
            if not (e["chi2"] > cur[k1]["chi2"] and e["chi2"] > cur[k2]["chi2"]):
                continue
            v1, v2 = vec(k1), vec(k2)
            a, b = int((v1 & v2).sum()), int((v1 & ~v2).sum())
            c, d = int((~v1 & v2).sum()), int((~v1 & ~v2).sum())
            if yates_chi2(a, b, c, d) > cut:
                drop.update((k1, k2))
        if not drop:
            return list(cur.values())
        for k in drop:
            del cur[k]


def genes_with(promoters: Promoters, motifs, within=None) -> list[str]:
    """The genes whose promoter holds every motif given, among `within` (all promoters when None)."""
    v = np.ones(len(promoters.genes), dtype=bool) if within is None else promoters.mask(within)
    for m in motifs:
        v &= promoters.has(m)
    return [promoters.genes[i] for i in np.nonzero(v)[0]]


# ------------------------------------------------------------------------------------------ expression

def normalize_profiles(x, ddof: int = 0) -> np.ndarray:
    """Each gene's profile over time brought to mean 0 and variance 1, as in Tavazoie et al. 1999.
    Rows are genes, columns time points. `ddof` 0 divides by n: with it the scores equal those of the
    paper's website to 12 decimals."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] < 2:
        raise ValueError("need a genes x time matrix with at least two time points")
    sd = x.std(axis=1, ddof=ddof, keepdims=True)
    if np.any(sd == 0):
        raise ValueError("a gene has a constant profile and cannot be normalized")
    return (x - x.mean(axis=1, keepdims=True)) / sd


def asd_score(x, ddof: int = 0) -> float:
    """Average standard deviation score, Score = E_i(sigma_g(X_ig)): the standard deviation over genes at each
    time point, averaged over time. Lower is more coherent. Rows are genes, columns time points."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 2 or x.shape[0] < 2:
        raise ValueError("need the profiles of at least two genes")
    return float(x.std(axis=0, ddof=ddof).mean())


# ------------------------------------------------------------------------------ over-represented TFs

def overrepresented_tfs(bound: dict[str, set], all_promoters, promoters_with_combination, p_threshold: float = 1e-2) -> list[dict]:
    """Step 4: the TFs bound to a significant number of the promoters given.

    `bound` maps a TF to the genes it binds (the paper: ChIP p-value < 0.01). K is the number of all promoters,
    T those bound by the TF, k the promoters with the combination and t those of them bound by the TF; the
    p-value is the hypergeometric P(X >= t). Returned in order of p-value, those below `p_threshold` only.
    """
    universe = set(all_promoters)
    chosen = set(promoters_with_combination) & universe
    K, k = len(universe), len(chosen)
    out = []
    for tf, genes in bound.items():
        g = set(genes) & universe
        t = len(g & chosen)
        p = hypergeom_upper(K, len(g), k, t)
        if p < p_threshold:
            out.append({"tf": tf, "K": K, "T": len(g), "k": k, "t": t, "p": p})
    out.sort(key=lambda r: (r["p"], r["tf"]))
    return out
