"""Make the fits' arithmetic the same on every x86-64 processor. Import before NumPy.

NumPy picks SIMD code for exp, log and friends at run time (AVX2 or AVX-512), and the two can differ in the last
bit. A quasi-Newton fit that creeps towards a zero variance, or that never converges, amplifies such a bit into a
different path, a different stopping point and sometimes a different status (tested: with AVX-512 switched off,
99 of 378 rerun replicates differed from records made with it on). Switching the AVX-512 targets off leaves the
AVX2/FMA3 code, which every current x86-64 runner has and which gives the same bits on Intel and AMD.

On another architecture (ARM64) there is nothing to switch off: NumPy has no AVX code there, and naming the
x86 features only makes it warn on every import. The variable is left alone and check() passes; whether that
machine's arithmetic gives the committed records is sim_check.py's question, not this module's.
"""
import os
import platform

AVX512 = "AVX512F AVX512CD AVX512_SKX AVX512_CLX AVX512_CNL AVX512_ICL AVX512_SPR"
X86_64 = platform.machine().lower() in ("x86_64", "amd64")
if X86_64:
    os.environ.setdefault("NPY_DISABLE_CPU_FEATURES", AVX512)


def check():
    """On x86-64, fail when NumPy was already imported with AVX-512 on, or AVX2 is missing."""
    if not X86_64:
        return
    import numpy
    f = numpy._core._multiarray_umath.__cpu_features__
    if f.get("AVX512F"):
        raise SystemExit("NumPy runs AVX-512 code: set NPY_DISABLE_CPU_FEATURES before importing it (pipeline/cpu_features.py)")
    if not f.get("AVX2"):
        raise SystemExit("this processor has no AVX2: the records were made with AVX2/FMA3 code")
