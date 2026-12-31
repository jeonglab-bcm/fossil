# The image every reproduction runs in and is checked in (#133). It holds what moves numbers and pixels from one
# runner to the next and that no requirements.txt pins: the BLAS and its CPU kernel, R and its CRAN snapshot, Java,
# Nextflow, fonts, the locale, LaTeX and poppler. A paper's own packages stay in its requirements.txt.
#
# Workflows name it by digest, never by tag: see "The CI image" in README.md. .github/workflows/ci-image.yml builds
# it. A fix to the environment is a change here, not a setting in one paper.
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09

# Every Ubuntu package, OpenBLAS included, comes from the archive as it stood at this time.
ARG UBUNTU_SNAPSHOT=20261215T000000Z
# CRAN as it stood on this day (binary packages for Ubuntu 24.04 from Posit Package Manager).
ARG CRAN_SNAPSHOT=2026-12-15
ARG NEXTFLOW_VERSION=26.04.3
ARG NEXTFLOW_SHA256=280d2307eab75dd0363a8e82cbc7161e31da4129027ea9444dfc4ccc289ad53f
ARG UV_VERSION=0.14.0
ARG UV_SHA256_AMD64=5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9
ARG UV_SHA256_ARM64=8c02faed8eca1fba99194a9ee56c4795ff78d894bb28559cc2898257d7a88fef

ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC
SHELL ["/bin/bash", "-euo", "pipefail", "-c"]

# The snapshot is served over https, so the certificates come first.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates \
 && apt-get update --snapshot "$UBUNTU_SNAPSHOT" \
 && apt-get install -y --no-install-recommends --allow-downgrades --snapshot "$UBUNTU_SNAPSHOT" \
      curl git jq procps unzip xz-utils zstd \
      build-essential gfortran pkg-config libcurl4-openssl-dev libssl-dev libxml2-dev \
      python3 python3-dev python3-venv \
      libopenblas0-pthread libopenblas-dev \
      r-base-core r-base-dev \
      openjdk-21-jre-headless \
      pandoc poppler-utils \
      texlive-latex-base texlive-pictures preview-latex-style \
      fontconfig fonts-dejavu-core fonts-liberation \
 && rm -rf /var/lib/apt/lists/*

# R installs from the CRAN snapshot; the user agent is what makes Package Manager send binaries.
RUN printf '%s\n' \
      "options(repos = c(CRAN = \"https://packagemanager.posit.co/cran/__linux__/noble/$CRAN_SNAPSHOT\")," \
      '        HTTPUserAgent = sprintf("R/%s R (%s)", getRversion(),' \
      '          paste(getRversion(), R.version$platform, R.version$arch, R.version$os)))' \
      >> /etc/R/Rprofile.site

# Python packages go into one environment, first on PATH, so a workflow's plain `pip install` works.
RUN python3 -m venv /opt/venv
ENV VIRTUAL_ENV=/opt/venv PATH=/opt/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

RUN curl -fsSL --retry 5 -o /usr/local/bin/nextflow \
      "https://github.com/nextflow-io/nextflow/releases/download/v$NEXTFLOW_VERSION/nextflow-$NEXTFLOW_VERSION-dist" \
 && echo "$NEXTFLOW_SHA256  /usr/local/bin/nextflow" | sha256sum -c - \
 && chmod 755 /usr/local/bin/nextflow

RUN case "$(dpkg --print-architecture)" in \
      amd64) arch=x86_64 sha=$UV_SHA256_AMD64 ;; \
      arm64) arch=aarch64 sha=$UV_SHA256_ARM64 ;; \
    esac \
 && curl -fsSL --retry 5 -o /tmp/uv.tar.gz \
      "https://github.com/astral-sh/uv/releases/download/$UV_VERSION/uv-$arch-unknown-linux-gnu.tar.gz" \
 && echo "$sha  /tmp/uv.tar.gz" | sha256sum -c - \
 && tar xzf /tmp/uv.tar.gz -C /usr/local/bin --strip-components=1 \
 && rm /tmp/uv.tar.gz

# OpenBLAS picks its kernel by CPU, so the same job passed on some runners and failed on others (#37). Haswell
# (AVX2) runs on every x86-64 runner; the variable has no effect on ARM. NumPy's NPY_DISABLE_CPU_FEATURES is not
# set here: its feature names depend on the NumPy version, which each paper pins.
ENV OPENBLAS_CORETYPE=Haswell PYTHONHASHSEED=0 MPLBACKEND=Agg

COPY test_image.sh /usr/local/bin/test-ci-image
RUN chmod 755 /usr/local/bin/test-ci-image
