#!/usr/bin/env bash
# Check that the CI image holds what the reproductions rely on, and print its versions. Run inside the image.
set -uo pipefail
fail=0
check() {  # check NAME WANT COMMAND...: the command's output must contain WANT
  local name=$1 want=$2 got
  shift 2
  got=$("$@" 2>&1) || { echo "FAIL $name: $* exited with an error: $(tail -n 3 <<<"$got")"; fail=1; return; }
  if grep -qF -- "$want" <<<"$got"; then
    echo "ok   $name: $(grep -F -m1 -- "$want" <<<"$got" | sed 's/^ *//')"
  else
    echo "FAIL $name: want $want, got: $(head -n 3 <<<"$got")"; fail=1
  fi
}
check "Python"            "Python 3.12"      python3 --version
check "pip environment"   "/opt/venv/"       pip --version
check "R"                 "R version 4.3.3"  Rscript -e 'cat(R.version.string)'
check "R uses OpenBLAS"   "openblas"         Rscript -e 'cat(extSoftVersion()[["BLAS"]])'
check "CRAN snapshot"     "noble/20"         Rscript -e 'cat(getOption("repos")[["CRAN"]])'
check "R solves"          "TRUE"             Rscript -e 'm <- crossprod(matrix(1:9 + 0, 3)) + diag(3); cat(all.equal(solve(m) %*% m, diag(3)))'
check "R package binary"  "installed"        Rscript -e 'install.packages("jsonlite", lib = tempdir(), quiet = TRUE); library(jsonlite, lib.loc = tempdir()); cat("installed", format(packageVersion("jsonlite", lib.loc = tempdir())))'
check "Java"              'version "21'      java -version
check "Nextflow"          "26.04.3"          nextflow -version
check "uv"                "uv 0.14.0"        uv --version
check "OpenBLAS kernel"   "Haswell"          printenv OPENBLAS_CORETYPE
check "locale"            "UTF-8"            locale charmap
check "poppler"           "pdftotext"        pdftotext -v
check "LaTeX"             "pdfTeX"           pdflatex --version
check "TikZ"              "tikz.sty"         kpsewhich tikz.sty
check "preview package"   "preview.sty"      kpsewhich preview.sty
check "sans font"         "DejaVu Sans"      fc-match sans
check "Helvetica stand-in" "Liberation Sans" fc-match "Liberation Sans"
check "pandoc"            "pandoc"           pandoc --version
check "git"               "git version"      git --version
check "gfortran"          "GNU Fortran"      gfortran --version
echo "OpenBLAS package: $(dpkg-query -W -f '${Version}' libopenblas0-pthread)"
exit $fail
